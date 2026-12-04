//! Run the NVIDIA GPU telemetry example workflow.
//!
//!     cargo run --example gpu-telemetry
fn main() -> xylem_cli::Void {
    xylem_cli::run_example("examples/gpu-telemetry/.xylem.jsonc")
}
