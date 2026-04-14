# Copyright © 2026 Devin B. Royal. All Rights Reserved.

import argparse
import dataclasses
import json
import sys


def main():
    parser = argparse.ArgumentParser(
        description="Unicode Distortion Engine CLI",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # ── generate ────────────────────────────────────────────────────────────
    gen_p = sub.add_parser("generate", help="Generate distorted Unicode strings")
    gen_p.add_argument("--profile", default="balanced",
                       choices=["safe", "balanced", "aggressive", "chaotic"])
    gen_p.add_argument("--length",  type=int, default=5,  help="Base character count")
    gen_p.add_argument("--count",   type=int, default=1,  help="Number of outputs")
    gen_p.add_argument("--seed",    type=int, default=None)
    gen_p.add_argument("--no-gpu",  action="store_true",  help="Disable GPU acceleration")
    gen_p.add_argument("--mode",    choices=["deterministic", "random"], default="random")

    # ── analyze ─────────────────────────────────────────────────────────────
    ana_p = sub.add_parser("analyze", help="Analyze a string's Unicode attack surface")
    ana_p.add_argument("text", nargs="?", help="Text to analyze (or pass via stdin)")
    ana_p.add_argument("--json", action="store_true", help="Output as JSON")

    # ── fuzz ─────────────────────────────────────────────────────────────────
    fuzz_p = sub.add_parser("fuzz", help="Browser fuzz a URL with generated payloads")
    fuzz_p.add_argument("url",           help="Target URL")
    fuzz_p.add_argument("--profile",     default="chaotic")
    fuzz_p.add_argument("--count",       type=int, default=5)
    fuzz_p.add_argument("--length",      type=int, default=10)
    fuzz_p.add_argument("--selector",    default="body")
    fuzz_p.add_argument("--no-headless", action="store_true")

    # ── ai-shape ─────────────────────────────────────────────────────────────
    ai_p = sub.add_parser("ai-shape", help="Use AI to recommend entropy config")
    ai_p.add_argument("--profile", default="balanced")
    ai_p.add_argument("--goal",    default="maximize visual confusion while remaining renderable")
    ai_p.add_argument("--api-key", default=None, help="Anthropic API key")

    # ── gpu-info ─────────────────────────────────────────────────────────────
    sub.add_parser("gpu-info", help="Show GPU backend information")

    args = parser.parse_args()

    # ── Dispatch ─────────────────────────────────────────────────────────────
    if args.command == "generate":
        from generator.generator import UnicodeGenerator
        seed = args.seed if args.mode == "deterministic" else None
        gen  = UnicodeGenerator(profile=args.profile, seed=seed, use_gpu=not args.no_gpu)
        for output in gen.generate_batch(count=args.count, length=args.length):
            print(output)

    elif args.command == "analyze":
        from analyzer.attack_surface import analyze
        text = args.text or sys.stdin.read().strip()
        report = analyze(text)
        if args.json:
            print(json.dumps(dataclasses.asdict(report), ensure_ascii=False, indent=2))
        else:
            d = dataclasses.asdict(report)
            for k, v in d.items():
                if k != "text":
                    print(f"  {k:<25} {v}")

    elif args.command == "fuzz":
        from generator.generator import UnicodeGenerator
        from fuzzer.browser_fuzzer import BrowserFuzzer
        gen = UnicodeGenerator(profile=args.profile)
        payloads = gen.generate_batch(count=args.count, length=args.length)
        fuzzer   = BrowserFuzzer(args.url, selector=args.selector, headless=not args.no_headless)
        results  = fuzzer.run_sync(payloads)
        print(fuzzer.report(results))

    elif args.command == "ai-shape":
        from generator.generator import UnicodeGenerator
        from ai_entropy.shaper import AIEntropyShaper
        gen    = UnicodeGenerator(profile=args.profile)
        shaper = AIEntropyShaper(gen, api_key=args.api_key)
        rec    = shaper.shape(goal=args.goal)
        print(json.dumps(rec, indent=2))

    elif args.command == "gpu-info":
        from gpu.gpu_renderer import backend_info
        print(json.dumps(backend_info(), indent=2))


if __name__ == "__main__":
    main()
