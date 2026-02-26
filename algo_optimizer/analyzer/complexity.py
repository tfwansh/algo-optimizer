"""
complexity.py — Empirical time and space complexity measurement.

Runs the detected function with increasing input sizes, measures
execution time (via timeit) and peak memory (via tracemalloc),
then fits curves to determine the Big-O complexity class.
"""

import ast
import copy
import random
import time
import timeit
import tracemalloc
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np


# --- Complexity class models ---

def _const(n, a):
    return a * np.ones_like(n, dtype=float)

def _log(n, a, b):
    return a * np.log2(n.astype(float) + 1) + b

def _linear(n, a, b):
    return a * n.astype(float) + b

def _nlogn(n, a, b):
    nf = n.astype(float)
    return a * nf * np.log2(nf + 1) + b

def _quadratic(n, a, b):
    return a * n.astype(float) ** 2 + b

def _cubic(n, a, b):
    return a * n.astype(float) ** 3 + b


COMPLEXITY_MODELS = {
    "O(1)":        (_const,     1),
    "O(log n)":    (_log,       2),
    "O(n)":        (_linear,    2),
    "O(n log n)":  (_nlogn,     2),
    "O(n²)":       (_quadratic, 2),
    "O(n³)":       (_cubic,     2),
}


@dataclass
class ComplexityResult:
    """Result of empirical complexity analysis."""
    time_complexity: str         # e.g. "O(n²)"
    space_complexity: str        # e.g. "O(n)"
    time_confidence: float       # R² value for time fit
    space_confidence: float      # R² value for space fit
    input_sizes: list[int] = field(default_factory=list)
    time_measurements: list[float] = field(default_factory=list)   # seconds
    space_measurements: list[float] = field(default_factory=list)  # bytes
    time_fit_params: dict = field(default_factory=dict)
    space_fit_params: dict = field(default_factory=dict)


def _fit_complexity(sizes: np.ndarray, measurements: np.ndarray) -> tuple[str, float, dict]:
    """
    Fit measured data to complexity models and return the best match.

    Returns: (complexity_class, r_squared, params_dict)
    """
    from scipy.optimize import curve_fit

    best_class = "O(n²)"
    best_r2 = -np.inf
    best_params = {}

    for class_name, (model_fn, n_params) in COMPLEXITY_MODELS.items():
        try:
            if n_params == 1:
                popt, _ = curve_fit(model_fn, sizes, measurements, p0=[1.0], maxfev=10000)
            else:
                popt, _ = curve_fit(model_fn, sizes, measurements, p0=[1.0] * n_params, maxfev=10000)

            predicted = model_fn(sizes, *popt)
            ss_res = np.sum((measurements - predicted) ** 2)
            ss_tot = np.sum((measurements - np.mean(measurements)) ** 2)

            if ss_tot == 0:
                r2 = 1.0 if ss_res == 0 else 0.0
            else:
                r2 = 1.0 - ss_res / ss_tot

            if r2 > best_r2:
                best_r2 = r2
                best_class = class_name
                best_params = {f"p{i}": float(v) for i, v in enumerate(popt)}

        except (RuntimeError, ValueError, TypeError):
            continue

    return best_class, float(best_r2), best_params


def _create_callable_from_source(source: str, func_name: str) -> Callable:
    """
    Dynamically compile a function from source code and return it as callable.
    """
    namespace = {}
    exec(compile(ast.parse(source), "<string>", "exec"), namespace)
    if func_name not in namespace:
        raise ValueError(f"Function '{func_name}' not found in source code")
    return namespace[func_name]


def measure_complexity(
    source: str,
    func_name: str,
    input_sizes: Optional[list[int]] = None,
    num_repeats: int = 3,
) -> ComplexityResult:
    """
    Empirically measure the time and space complexity of a function.

    Args:
        source: Python source code containing the function
        func_name: Name of the function to measure
        input_sizes: List of N values to test (default: [100, 250, 500, 1000, 2000, 4000])
        num_repeats: Number of repetitions per measurement

    Returns:
        ComplexityResult with detected complexities and raw data
    """
    if input_sizes is None:
        input_sizes = [100, 250, 500, 1000, 2000, 4000]

    func = _create_callable_from_source(source, func_name)

    time_measurements = []
    space_measurements = []

    for n in input_sizes:
        # Generate random input
        test_data = [random.randint(0, 10 * n) for _ in range(n)]

        # --- Time measurement ---
        times = []
        for _ in range(num_repeats):
            data_copy = list(test_data)
            start = time.perf_counter()
            func(data_copy)
            end = time.perf_counter()
            times.append(end - start)
        time_measurements.append(float(np.median(times)))

        # --- Space measurement ---
        data_copy = list(test_data)
        tracemalloc.start()
        func(data_copy)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        space_measurements.append(float(peak))

    # Fit curves
    sizes_arr = np.array(input_sizes, dtype=float)
    times_arr = np.array(time_measurements, dtype=float)
    space_arr = np.array(space_measurements, dtype=float)

    time_class, time_r2, time_params = _fit_complexity(sizes_arr, times_arr)
    space_class, space_r2, space_params = _fit_complexity(sizes_arr, space_arr)

    return ComplexityResult(
        time_complexity=time_class,
        space_complexity=space_class,
        time_confidence=time_r2,
        space_confidence=space_r2,
        input_sizes=input_sizes,
        time_measurements=time_measurements,
        space_measurements=space_measurements,
        time_fit_params=time_params,
        space_fit_params=space_params,
    )
