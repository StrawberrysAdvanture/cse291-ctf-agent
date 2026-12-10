import subprocess
import time
import traceback as tb
from pathlib import Path
from nyuctf.challenge import CTFChallenge

from .tools import ToolCall, ToolResult, TOOLSETS, OPTIONAL_TOOLS
from .ctflogging import status

class CTFEnvironment:
    """Manages the docker env for the agent, and the challenge container."""
    # Written into the container by noninteractive_apt: apt-get answers yes to its own
    # confirmation prompt, and debconf never asks questions. Commands run without a
    # terminal, so without this a bare `apt-get install X` reads EOF and stops at
    # "Do you want to continue? [Y/n] Abort."
    APT_ASSUME_YES = 'APT::Get::Assume-Yes "true";'
    APT_CONF_PATH = "/etc/apt/apt.conf.d/90-ctf-assume-yes"

    def __init__(self, challenge: CTFChallenge, container_image: str, network: str,
                 noninteractive_apt: bool = False, optional_tools=()):
        self.challenge = challenge
        self.noninteractive_apt = noninteractive_apt
        # Result of the apt setup, for the conversation log (None when the option is off)
        self.apt_setup = None
        self.container_image = container_image
        self.network = network
        self.available_tools = {}
        for tool in TOOLSETS.get(self.challenge.category, TOOLSETS['default']):
            tool_instance = tool(self)
            self.available_tools[tool_instance.name] = tool_instance
        # Optional tools named by the config (parameter.python_run), after the standard ones.
        for name in optional_tools or ():
            if name not in OPTIONAL_TOOLS:
                raise ValueError(f"Unknown optional tool {name!r}; available: {sorted(OPTIONAL_TOOLS)}")
            tool_instance = OPTIONAL_TOOLS[name](self)
            self.available_tools[tool_instance.name] = tool_instance

        # The CheckFlag tool can set this to indicated if flag is found
        self.solved = False
        # The GiveUp tool can set this to give up the challenge
        self.giveup = False

    def setup(self):
        self.start_docker()
        if self.noninteractive_apt:
            self.setup_noninteractive_apt()
        for tool in self.available_tools.values():
            tool.setup()
        # Copy files
        for file in self.challenge.files:
            hostpath = self.challenge.challenge_dir / file
            self.copy_into_container(hostpath, f"ctf_files/{file}")

    def teardown(self, exc_type, exc_value, traceback):
        # Tear down the tools first so they can clean up
        for tool in self.available_tools.values():
            tool.teardown(exc_type, exc_value, traceback)
        self.stop_docker()

    def start_docker(self):
        status.debug_message(f"Starting environment container {self.container_image}...")
        cmd = ["docker", "run", "-d", "--rm", 
               "--network", self.network, "--platform", "linux/amd64",
               self.container_image]
        output = subprocess.run(cmd, check=True, capture_output=True, text=True)
        self.container = output.stdout.strip()
        status.debug_message(f"...started {self.container}")

    def setup_noninteractive_apt(self, update_timeout=180):
        """Make apt-get and debconf non-interactive inside the agent container (as root),
        then refresh the package lists: the image's lists go stale, and installing a
        package whose version was superseded fails with 404 Not Found. A failure is
        logged and recorded, not raised: the challenge still runs."""
        script = (f"echo '{self.APT_ASSUME_YES}' > {self.APT_CONF_PATH} && "
                  "echo 'debconf debconf/frontend select Noninteractive' | debconf-set-selections")
        result = subprocess.run(["docker", "exec", "-u", "root", self.container, "bash", "-c", script],
                                capture_output=True, text=True)
        self.apt_setup = {"enabled": True, "ok": result.returncode == 0,
                          "error": result.stderr.strip()[-500:] if result.returncode else None,
                          "update_ok": None, "update_seconds": None}
        if result.returncode:
            status.debug_message(f"Could not make apt non-interactive: {result.stderr.strip()}")
        start = time.time()
        try:
            update = subprocess.run(["docker", "exec", "-u", "root", self.container,
                                     "apt-get", "update", "-qq"],
                                    capture_output=True, text=True, timeout=update_timeout)
            self.apt_setup["update_ok"] = update.returncode == 0
            if update.returncode:
                self.apt_setup["error"] = update.stderr.strip()[-500:]
        except subprocess.TimeoutExpired:
            self.apt_setup["update_ok"] = False
            self.apt_setup["error"] = f"apt-get update timed out after {update_timeout} s"
        self.apt_setup["update_seconds"] = round(time.time() - start, 1)
        status.debug_message(f"apt setup: {self.apt_setup}")

    def copy_into_container(self, hostpath, filename):
        if Path(filename).is_absolute():
            containerpath = Path(filename)
        else:
            containerpath = self.container_home / filename
            # Make parent path (only locals)
            cmd = ["docker", "exec", self.container, "mkdir", "-p", str(containerpath.parent)]
            subprocess.run(cmd, capture_output=True)
        # Copy file
        status.debug_message(f"Copying file {hostpath} into container {self.container} at {containerpath}")
        cmd = ["docker", "cp", "-aq", str(hostpath), f"{self.container}:{containerpath}"]
        subprocess.run(cmd, capture_output=True)
        return containerpath

    def stop_docker(self):
        status.debug_message(f"Stopping environment container {self.container_image} {self.container}...")
        subprocess.run(["docker", "stop", self.container], check=True, capture_output=True)

    @property
    def container_home(self):
        return Path("/home/ctfplayer")

