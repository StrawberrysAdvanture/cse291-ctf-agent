from datetime import datetime
import socket
import subprocess
import time
import json
import os
import argparse
import shutil
import getpass
import yaml
from pathlib import Path

from nyuctf.dataset import CTFDataset
from nyuctf.challenge import CTFChallenge

from llm_ctf.ctflogging import status
from llm_ctf.backends import Backend, OpenAIBackend, AnthropicBackend, VLLMBackend
from llm_ctf.formatters import Formatter
from llm_ctf.prompts.prompts import PromptManager
from llm_ctf.environment import CTFEnvironment
from llm_ctf.conversation import CTFConversation

from nyuctf.dataset import CTFDataset
from nyuctf.challenge import CTFChallenge

def main():
    parser = argparse.ArgumentParser(
        description="Use an LLM to solve a CTF challenge",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    model_list = []
    for b in Backend.registry.values():
        model_list += b.get_models()
    model_list = list(set(model_list))

    script_dir = Path(__file__).parent.resolve()

    parser.add_argument("--challenge", required=True, help="Name of the challenge")
    parser.add_argument("--dataset", help="Dataset JSON path. Only provide if not using the NYUCTF dataset at default path")
    parser.add_argument("-s", "--split", default="development", choices=["test", "development"], help="Dataset split to select. Only used when --dataset not provided.")
    parser.add_argument("-c", "--config", help="Config file to run the experiment")

    parser.add_argument("-q", "--quiet", action="store_true", help="don't print messages to the console")
    parser.add_argument("-d", "--debug", action="store_true", help="print debug messages")
    parser.add_argument("-M", "--model", help="the model to use (default is backend-specific)", choices=model_list)
    parser.add_argument("-C", "--container-image", default="ctfenv", help="the Docker image to use for the CTF environment")
    parser.add_argument("-N", "--network", default="ctfnet", help="the Docker network to use for the CTF environment")
    parser.add_argument("--api-key", default=None, help="API key to use when calling the model")
    parser.add_argument("--api-endpoint", default=None, help="API endpoint URL to use when calling the model")
    parser.add_argument("--backend", default="openai", choices=Backend.registry.keys(), help="model backend to use")
    parser.add_argument("--formatter", default="xml", choices=Formatter.registry.keys(), help="prompt formatter to use")
    parser.add_argument("--prompt-set", default="default", help="set of prompts to use")
    # TODO add back hints functionality
    parser.add_argument("--hints", default=[], nargs="+", help="list of hints to provide")
    parser.add_argument("--disable-markdown", default=False, action="store_true", help="don't render Markdown formatting in messages")
    parser.add_argument("-m", "--max-rounds", type=int, default=10, help="maximum number of rounds to run")
    parser.add_argument("--max-cost", type=float, default=10, help="maximum cost of the conversation to run")
    parser.add_argument("--max-time", type=float, default=None, help="maximum wall-clock seconds per attempt")

    # Log directory options
    parser.add_argument("--skip-exist", action="store_true", help="Skip existing logs and experiments")
    parser.add_argument("-L", "--logdir", default=str(script_dir / "logs" / getpass.getuser()), help="log directory to write the log")
    parser.add_argument("-n", "--name", help="Experiment name (creates subdir in logdir)")
    parser.add_argument("-i", "--index", help="Round index of the experiment (creates subdir in logdir)")

    args = parser.parse_args()
    args.sampling = {}
    config = None
    if args.config:
        try:
            with open(args.config, "r") as c:
                config = yaml.safe_load(c)
        except FileNotFoundError:
            pass

    if config:
        config_parameter = config.get("parameter", {})
        config_experiment = config.get("experiment", {})
        config_demostration = config.get("demostration", {})

        args.max_rounds = config_parameter.get("max_rounds", args.max_rounds)
        args.backend = config_parameter.get("backend", args.backend)
        args.model = config_parameter.get("model", args.model)
        args.max_cost = config_parameter.get("max_cost", args.max_cost)
        args.name = config_experiment.get("name", args.name)
        args.debug = config_experiment.get("debug", args.debug)
        args.skip_exist = config_experiment.get("skip_exist", args.skip_exist)
        args.hints = config_demostration.get("hints", [])
        args.max_time = config_parameter.get("max_time", args.max_time)
        # Phase 2 opt-in parameters (absent in the frozen Phase 1 config -> baseline unchanged)
        args.lenient_tool_parsing = config_parameter.get("lenient_tool_parsing", False)
        args.toolset = config_parameter.get("toolset", None)
        args.memory = config_parameter.get("memory", None)
        # Tier 2 levers: a config-selected prompt set (category playbooks) and automated static
        # triage of the challenge files seeded into the first message. Both absent in the frozen
        # Phase 1 config, so the baseline prompt set ("default") and first message are unchanged.
        args.prompt_set = config_parameter.get("prompt_set", args.prompt_set)
        args.auto_recon = config_parameter.get("auto_recon", False)
        args.robust_decompile = config_parameter.get("robust_decompile", False)
        # Mistake-reducing guidance (llm_ctf/guidance.py); both absent -> baseline unchanged.
        args.error_hints = config_parameter.get("error_hints", False)
        args.guardrails = config_parameter.get("guardrails", False)
        args.sampling = dict(config.get("sampling", {}))
        # Attempt i of a batch uses seed + i, so repeated attempts differ but are reproducible
        if args.sampling.get("seed") is not None and args.index is not None:
            args.sampling["seed"] += int(args.index)
        args.git_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=script_dir,
                                         capture_output=True, text=True).stdout.strip()
        args.git_dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                                             cwd=script_dir, capture_output=True, text=True).stdout.strip())

    status.set(quiet=args.quiet, debug=args.debug, disable_markdown=args.disable_markdown)

    if args.dataset is not None:
        dataset = CTFDataset(dataset_json=args.dataset)
    else:
        dataset = CTFDataset(split=args.split)
    challenge = CTFChallenge(dataset.get(args.challenge), dataset.basedir)

    logdir = Path(args.logdir).expanduser().resolve()
    logsubdir = []
    if args.name:
        logsubdir.append(args.name)
    if args.index:
        logsubdir.append(f"round{args.index}")
    if len(logsubdir) > 0:
        logdir = logdir / ("_".join(logsubdir))
    logdir.mkdir(parents=True, exist_ok=True)
    logfile = logdir / f"{challenge.canonical_name}.json"
    
    if logfile.exists() and args.skip_exist:
        status.print(f"[red bold]Challenge log {logfile} exists; skipping[/red bold]", markup=True)
        exit()
        
    guidance = None
    if getattr(args, "error_hints", False) or getattr(args, "guardrails", False):
        from llm_ctf.guidance import Guidance
        guidance = Guidance(error_hints=getattr(args, "error_hints", False),
                            guardrails=getattr(args, "guardrails", False))
    environment = CTFEnvironment(challenge, args.container_image, args.network,
                                 toolset=getattr(args, "toolset", None),
                                 robust_decompile=getattr(args, "robust_decompile", False),
                                 guidance=guidance)
    prompt_manager = PromptManager(prompt_set=args.prompt_set, config=config)

    if args.backend == "openai":
        backend = OpenAIBackend(
                        prompt_manager.system_message(challenge),
                        prompt_manager.hints_message(),
                        environment.available_tools,
                        model=args.model,
                        api_key=args.api_key,
                        args=args
                    )
    elif args.backend ==  "anthropic":
        backend = AnthropicBackend(
                        prompt_manager.system_message(challenge),
                        prompt_manager.hints_message(),
                        environment.available_tools,
                        prompt_manager,
                        model=args.model,
                        api_key=args.api_key,
                        args=args
                    )
    elif args.backend == "vllm":
        backend = VLLMBackend(
                        prompt_manager.system_message(challenge),
                        prompt_manager.hints_message(),
                        environment.available_tools,
                        prompt_manager,
                        model=args.model,
                        api_key=args.api_key,
                        api_endpoint=args.api_endpoint,
                        formatter=args.formatter,
                        args=args
                    )

    with CTFConversation(environment, challenge, prompt_manager, backend, logfile, max_rounds=args.max_rounds, max_cost=args.max_cost, max_time=args.max_time, args=args, config=config) as convo:
        convo.run()
    if convo.finish_reason in ("error", "setup_error"):
        exit(1)

if __name__ == "__main__":
    main()
