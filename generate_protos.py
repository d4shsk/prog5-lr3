import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run_protoc(cwd: Path, include_dir: str, proto_files: list[str], with_grpc: bool = True) -> None:
    cmd = [
        sys.executable,
        "-m",
        "grpc_tools.protoc",
        "-I",
        include_dir,
        "--python_out=.",
        "--pyi_out=.",
    ]
    if with_grpc:
        cmd.append("--grpc_python_out=.")
    cmd.extend(proto_files)
    subprocess.run(cmd, cwd=cwd, check=True)


def main() -> None:
    practice_dir = ROOT / "practice"
    run_protoc(
        practice_dir,
        "protos",
        [
            "protos/library/v1/library.proto",
            "protos/library/v1/library_service.proto",
            "protos/helloworld.proto",
            "protos/stats.proto",
        ],
        with_grpc=True,
    )
    run_protoc(
        practice_dir,
        "protos",
        [
            "protos/encoding_demo.proto",
            "protos/evolution/v1/user.proto",
            "protos/evolution/v2/user.proto",
        ],
        with_grpc=False,
    )

    for service in ("recommendations", "marketplace"):
        run_protoc(
            ROOT / "microservices" / service,
            "../protos",
            ["../protos/recommendations.proto"],
            with_grpc=True,
        )

    print("Protobuf and gRPC files generated")


if __name__ == "__main__":
    main()
