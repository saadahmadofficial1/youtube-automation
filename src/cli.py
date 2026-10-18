import argparse
import json
from pathlib import Path
from .pipeline import Pipeline, load_config
from .youtube_upload import approve, publish, PublishError

def main():
    parser = argparse.ArgumentParser(prog="european-wisdom")
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new"); new.add_argument("topic")
    run = sub.add_parser("run"); run.add_argument("job_id"); run.add_argument("--smoke", action="store_true")
    upload = sub.add_parser("upload"); upload.add_argument("job_id")
    for command in ("approve", "publish"):
        sub.add_parser(command).add_argument("job_id")
    args = parser.parse_args(); root = Path.cwd(); pipeline = Pipeline(root, load_config(root / "config/pipeline.json"))
    if args.command == "new": result = pipeline.create_job(args.topic)
    elif args.command == "run": result = pipeline.run(args.job_id, args.smoke)
    elif args.command == "approve": result = approve(pipeline, args.job_id)
    elif args.command == "publish":
        try:
            result = publish(pipeline, args.job_id)
        except (PublishError, OSError, ValueError, KeyError):
            parser.exit(1, "Publishing stopped; inspect local job state. No secrets displayed.\n")
    else: result = pipeline.upload(args.job_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__": main()
