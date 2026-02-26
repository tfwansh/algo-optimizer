"""
cli.py -- Command-line interface and main pipeline.

Usage:
    python -m algo_optimizer <input_file.py> [--visualize] [--output <output.py>]
"""

import argparse
import os
import sys
import textwrap
import time

from .analyzer.ast_detector import detect_algorithm, DetectionResult
from .analyzer.complexity import measure_complexity
from .visualizer.plotter import plot_complexity, plot_comparison
from .optimizer.transformer import optimize_source
from .utils.code_io import read_source, write_source


def _print_header():
    print(textwrap.dedent("""\
    ==============================================================
        AlgoOptimizer v0.1.0
        Automatic Algorithm Complexity Analyzer & Optimizer
    ==============================================================
    """))


def _print_detection(results: list[DetectionResult]):
    if not results:
        print("  [X] No known O(n^2) sorting patterns detected.")
        return

    for r in results:
        print(f"  [OK] Detected: {r.algorithm_name}")
        print(f"     Function: {r.function_name}()")
        print(f"     Time Complexity: {r.time_complexity}")
        print(f"     Space Complexity: {r.space_complexity}")
        print(f"     Confidence: {r.confidence:.0%}")
        print(f"     Details: {r.details}")
        print()


def run_pipeline(
    input_path: str,
    output_path: str = None,
    visualize: bool = True,
    chart_dir: str = ".",
    input_sizes: list[int] = None,
) -> dict:
    """
    Execute the full AlgoOptimizer pipeline.

    Returns a dict with keys: detections, before_complexity, after_complexity,
    optimized_source, chart_paths
    """
    _print_header()
    result = {
        "detections": [],
        "before_complexity": None,
        "after_complexity": None,
        "optimized_source": None,
        "chart_paths": [],
    }

    # --- Step 1: Read source ---
    print("[1] Reading source file...")
    source = read_source(input_path)
    print(f"   Loaded: {input_path}\n")

    # --- Step 2: Detect algorithms ---
    print("[2] Analyzing AST for sorting patterns...")
    detections = detect_algorithm(source)
    _print_detection(detections)
    result["detections"] = detections

    if not detections:
        print("  [!] No optimizable patterns found. Exiting.")
        return result

    # Use the highest-confidence detection
    primary = detections[0]

    # --- Step 3: Measure complexity (before) ---
    print("[3] Measuring empirical complexity (BEFORE optimization)...")
    print(f"   Running {primary.function_name}() with increasing input sizes...")
    t0 = time.time()
    before = measure_complexity(source, primary.function_name, input_sizes=input_sizes)
    elapsed = time.time() - t0
    print(f"   Completed in {elapsed:.1f}s")
    print(f"   Time Complexity: {before.time_complexity} (R2={before.time_confidence:.3f})")
    print(f"   Space Complexity: {before.space_complexity} (R2={before.space_confidence:.3f})\n")
    result["before_complexity"] = before

    # --- Step 4: Visualize (before) ---
    if visualize:
        print("[4] Generating complexity chart (BEFORE)...")
        before_chart = os.path.join(chart_dir, "complexity_before.png")
        plot_complexity(
            before.input_sizes, before.time_measurements, before.space_measurements,
            before.time_complexity, before.space_complexity,
            title=f"Before Optimization - {primary.algorithm_name}",
            output_path=before_chart,
        )
        print(f"   Saved: {before_chart}\n")
        result["chart_paths"].append(before_chart)

    # --- Step 5: Optimize ---
    print("[5] Optimizing code (replacing with merge sort)...")
    optimized = optimize_source(source, detections)
    print(f"   [OK] Transformed {primary.function_name}() -> merge sort\n")
    result["optimized_source"] = optimized

    # --- Step 6: Measure complexity (after) ---
    print("[6] Measuring empirical complexity (AFTER optimization)...")
    after = measure_complexity(optimized, primary.function_name, input_sizes=input_sizes)
    print(f"   Time Complexity: {after.time_complexity} (R2={after.time_confidence:.3f})")
    print(f"   Space Complexity: {after.space_complexity} (R2={after.space_confidence:.3f})\n")
    result["after_complexity"] = after

    # --- Step 7: Visualize (comparison) ---
    if visualize:
        print("[7] Generating comparison chart (BEFORE vs AFTER)...")
        comparison_chart = os.path.join(chart_dir, "complexity_comparison.png")
        plot_comparison(
            before.input_sizes,
            before.time_measurements, after.time_measurements,
            before.space_measurements, after.space_measurements,
            before.time_complexity, after.time_complexity,
            before.space_complexity, after.space_complexity,
            title=f"Optimization: {primary.algorithm_name} -> Merge Sort",
            output_path=comparison_chart,
        )
        print(f"   Saved: {comparison_chart}\n")
        result["chart_paths"].append(comparison_chart)

    # --- Step 8: Write output ---
    if output_path:
        print(f"[8] Writing optimized code to {output_path}...")
        write_source(output_path, optimized, format_output=False)
        print(f"   Done!\n")
    else:
        print("-" * 60)
        print("OPTIMIZED CODE:")
        print("-" * 60)
        print(optimized)
        print("-" * 60)

    # --- Summary ---
    before_time = before.time_measurements[-1] if before.time_measurements else 0
    after_time = after.time_measurements[-1] if after.time_measurements else 0
    if after_time > 0:
        speedup = before_time / after_time
    else:
        speedup = float("inf")

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Detected:     {primary.algorithm_name} ({primary.time_complexity})")
    print(f"  Optimized to: merge_sort (O(n log n))")
    print(f"  Time:         {before.time_complexity} -> {after.time_complexity}")
    print(f"  Space:        {before.space_complexity} -> {after.space_complexity}")
    print(f"  Speedup:      {speedup:.1f}x at n={before.input_sizes[-1]}")
    print("=" * 60)

    return result


def main():
    parser = argparse.ArgumentParser(
        prog="algo_optimizer",
        description="AlgoOptimizer -- Automatic Algorithm Complexity Analyzer & Optimizer",
    )
    parser.add_argument(
        "input_file",
        help="Path to the Python file containing a sorting algorithm",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Path to write the optimized Python file (default: print to stdout)",
    )
    parser.add_argument(
        "--visualize", "-v",
        action="store_true",
        default=False,
        help="Generate complexity visualization charts",
    )
    parser.add_argument(
        "--chart-dir",
        default=".",
        help="Directory to save charts (default: current directory)",
    )
    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=None,
        help="Input sizes for benchmarking (default: 100 250 500 1000 2000 4000)",
    )
    args = parser.parse_args()

    if not os.path.exists(args.input_file):
        print(f"Error: File not found: {args.input_file}", file=sys.stderr)
        sys.exit(1)

    run_pipeline(
        input_path=args.input_file,
        output_path=args.output,
        visualize=args.visualize,
        chart_dir=args.chart_dir,
        input_sizes=args.sizes,
    )


if __name__ == "__main__":
    main()
