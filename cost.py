"""Hush: what one answer costs on our machine and in the cloud."""
import argparse
import json
import time
from pathlib import Path

import ollama

import ask
import score

HERE = Path(__file__).parent
PRICES = HERE / "prices.json"
COSTS = HERE / "costs.json"
MILLION = 1_000_000


def measure(client, cases):
    runs = []
    for case in cases:
        start = time.perf_counter()
        response = score.ask_case(client, ask.MODEL, case, think=False)
        answer = response.message.content
        runs.append({
            "id": case["id"],
            "seconds": time.perf_counter() - start,
            "prompt": response.prompt_eval_count,
            "output": response.eval_count,
            "passed": score.passed(answer, case["expect"]),
        })
        print(f"{case['id']:2} {runs[-1]['seconds']:5.1f} s")
    return runs


def average(runs, key):
    return sum(run[key] for run in runs) / len(runs)


def cloud_cost(prompt, output, price):
    dollars = prompt * price["input"] + output * price["output"]
    return dollars / MILLION


def local_cost(seconds, watts, kwh_price):
    kwh = watts * seconds / 3600 / 1000
    return kwh * kwh_price


def break_even(hardware, cloud, local):
    saving = cloud - local  # what each local answer saves
    if saving <= 0:
        return "never: here costs more per answer"
    answers = hardware / saving
    return f"hardware paid back after {answers:,.0f} answers"


def report(runs, prices, watts=None, kwh_price=None, hardware=None):
    seconds = average(runs, "seconds")
    prompt = average(runs, "prompt")
    output = average(runs, "output")
    passed = sum(run["passed"] for run in runs)
    print(f"answers: {len(runs)}, passed {passed}/{len(runs)}")
    print(f"per answer: {seconds:.1f} s, {prompt:.0f} tokens in, "
          f"{output:.0f} tokens out")
    local = None
    if watts and kwh_price:
        local = local_cost(seconds, watts, kwh_price)
        print(f"local, {watts} W at ${kwh_price}/kWh (your inputs): "
              f"${local * 1000:.4f} per 1,000 answers")
    else:
        print("local electricity: unknown (pass --watts and --kwh-price)")
    print(f"cloud prices as published on {prices['checked']}:")
    for price in prices["models"]:
        cloud = cloud_cost(prompt, output, price)
        line = f"  {price['name']:22} ${cloud * 1000:.4f} per 1,000"
        if hardware and local is not None:
            line += " | " + break_even(hardware, cloud, local)
        print(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--watts", type=float)
    parser.add_argument("--kwh-price", type=float)
    parser.add_argument("--hardware", type=float, help="dollars")
    args = parser.parse_args()
    if args.measure:
        runs = measure(ollama.Client(), score.load_cases())
        COSTS.write_text(json.dumps(runs, indent=2) + "\n")
    runs = json.loads(COSTS.read_text())
    prices = json.loads(PRICES.read_text())
    report(runs, prices, args.watts, args.kwh_price, args.hardware)


if __name__ == "__main__":
    main()
