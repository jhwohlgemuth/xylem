#!/usr/bin/env python3
"""Generate optional CUDA utilization for the GPU telemetry example."""

import sys
import time

DELAY_SECONDS = 4.0
LOAD_SECONDS = 8.0


def main() -> int:
    try:
        import torch
    except Exception as error:  # noqa: BLE001 - the example remains usable without PyTorch
        print(f"PyTorch unavailable ({error}); waiting {DELAY_SECONDS:.0f}s without CUDA load.")
        time.sleep(DELAY_SECONDS)
        return 0

    if not torch.cuda.is_available():
        print(f"PyTorch cannot see CUDA; waiting {DELAY_SECONDS:.0f}s without CUDA load.")
        time.sleep(DELAY_SECONDS)
        return 0

    device = torch.device("cuda")
    left = torch.rand((4096, 4096), device=device)
    right = torch.rand((4096, 4096), device=device)
    torch.cuda.synchronize()

    started = time.monotonic()
    iterations = 0
    while time.monotonic() - started < LOAD_SECONDS:
        torch.mm(left, right)
        torch.cuda.synchronize()
        iterations += 1

    print(f"Completed {iterations} 4096x4096 matrix multiplications on {torch.cuda.get_device_name(0)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
