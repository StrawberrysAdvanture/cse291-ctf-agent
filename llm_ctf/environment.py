import subprocess
import traceback as tb
from pathlib import Path
from nyuctf.challenge import CTFChallenge

from .tools import ToolCall, ToolResult, TOOLSETS, PHASE2_EXTRA
from .tools.modules import ALL
from .ctflogging import status
from .recon import RECON_SCRIPT, format_recon_block

# Phase 2 opt-in toolsets are cumulative: each value names the PHASE2_ONLY tools it adds on top of
# the frozen Phase 1 set. "phase2" is interactive_command-only (unchanged from the combined_awq run);
# "phase2script" adds the scripting tool; "phase2symbolic" adds the angr solver as well.
PHASE2_TOOLSETS = {
    "phase2":         {"interactive_command"},
    "phase2script":   {"interactive_command", "run_script"},
    "phase2symbolic": {"interactive_command", "run_script", "symbolic_solve"},
}

class CTFEnvironment:
    """Manages the docker env for the agent, and the challenge container."""
    def __init__(self, challenge: CTFChallenge, container_image: str, network: str, toolset: str = None,
                 robust_decompile: bool = False, guidance=None):
        self.challenge = challenge
        self.container_image = container_image
        self.network = network
        self.toolset = toolset
        # Phase 2 opt-in: robust decompile/disassemble feedback (list functions on a miss).
        self.robust_decompile = robust_decompile
        # Phase 2 opt-in: mistake-reducing guidance (error hints + guardrails). None -> no-op.
        self.guidance = guidance
        self.available_tools = {}
        tools = list(TOOLSETS.get(self.challenge.category, TOOLSETS['default']))
        # Phase 2 opt-in: cumulative toolset values add specific PHASE2_ONLY tools by name. Absent
        # toolset (the frozen baseline) leaves the tool list exactly as before, and "phase2" stays
        # interactive_command-only so the combined_awq ablation is byte-for-byte reproducible.
        extra_names = PHASE2_TOOLSETS.get(toolset)
        if extra_names:
            tools += [t for t in PHASE2_EXTRA
                      if t.NAME in extra_names
                      and (t.CATEGORIES is ALL or self.challenge.category in t.CATEGORIES)]
        for tool in tools:
            tool_instance = tool(self)
            self.available_tools[tool_instance.name] = tool_instance

        # The CheckFlag tool can set this to indicated if flag is found
        self.solved = False
        # The GiveUp tool can set this to give up the challenge
        self.giveup = False
        # Every flag passed to the CheckFlag tool, in order
        self.submitted_flags = []
        self.container = None

    def setup(self):
        self.start_docker()
        for tool in self.available_tools.values():
            tool.setup()
        # Copy files
        for file in self.challenge.files:
            hostpath = self.challenge.challenge_dir / file
            self.copy_into_container(hostpath, f"ctf_files/{file}")

    def recon_summary(self, timeout: float = 60.0) -> str:
        """Opt-in (parameter.auto_recon): run the static-triage script once in the container and
        return a bounded, labelled block to prepend to the first message. Returns "" when there are
        no files, no container, or the triage fails/produces nothing, so it can never break a run."""
        if not self.container or not self.challenge.files:
            return ""
        try:
            out = subprocess.run(
                ["docker", "exec", self.container, "bash", "-c", RECON_SCRIPT],
                capture_output=True, text=True, timeout=timeout,
            ).stdout
        except Exception as e:
            status.debug_message(f"auto_recon skipped: {e}")
            return ""
        return format_recon_block(out)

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
        if not self.container:
            return
        status.debug_message(f"Stopping environment container {self.container_image} {self.container}...")
        subprocess.run(["docker", "stop", self.container], check=True, capture_output=True)

    def network_is_internal(self):
        """True if the agent's Docker network has no route to the internet."""
        out = subprocess.run(["docker", "network", "inspect", "-f", "{{.Internal}}", self.network],
                             capture_output=True, text=True)
        return out.stdout.strip() == "true"

    @property
    def container_home(self):
        return Path("/home/ctfplayer")

