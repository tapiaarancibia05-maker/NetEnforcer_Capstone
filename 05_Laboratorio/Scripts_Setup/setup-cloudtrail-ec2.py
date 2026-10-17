"""Crea CloudTrail multirregión con validación de integridad (auditoría R4).

Uso (desde el PC con perfil AWS cursor):
  python setup-cloudtrail-ec2.py

Idempotente: si el trail/bucket ya existen, solo verifica y arranca logging.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ACCOUNT = "217722172106"
REGION = "us-east-1"
PROFILE = "cursor"
BUCKET = f"netenforcer-cloudtrail-{ACCOUNT}"
TRAIL = "netenforcer-management-events"
TRAIL_ARN = f"arn:aws:cloudtrail:{REGION}:{ACCOUNT}:trail/{TRAIL}"


def aws(*args: str) -> subprocess.CompletedProcess[str]:
    cmd = ["aws", *args, "--profile", PROFILE, "--region", REGION]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def aws_ok(*args: str) -> str:
    proc = aws(*args)
    if proc.returncode != 0:
        print(proc.stderr or proc.stdout, file=sys.stderr)
        raise SystemExit(proc.returncode)
    return proc.stdout.strip()


def main() -> None:
    print(f"=== bucket {BUCKET} ===")
    created = aws("s3api", "create-bucket", "--bucket", BUCKET, "--acl", "private")
    if created.returncode != 0 and "BucketAlreadyOwnedByYou" not in (
        created.stderr + created.stdout
    ):
        if "BucketAlreadyExists" in (created.stderr + created.stdout):
            print("Bucket ya existe (otra cuenta?) — aborto")
            raise SystemExit(1)
        # us-east-1 create may fail if exists owned by us
        if "already own" not in (created.stderr + created.stdout).lower():
            # try head
            head = aws("s3api", "head-bucket", "--bucket", BUCKET)
            if head.returncode != 0:
                print(created.stderr or created.stdout, file=sys.stderr)
                raise SystemExit(created.returncode)
    print("OK bucket")

    aws_ok(
        "s3api",
        "put-public-access-block",
        "--bucket",
        BUCKET,
        "--public-access-block-configuration",
        "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true",
    )

    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "AWSCloudTrailAclCheck",
                "Effect": "Allow",
                "Principal": {"Service": "cloudtrail.amazonaws.com"},
                "Action": "s3:GetBucketAcl",
                "Resource": f"arn:aws:s3:::{BUCKET}",
                "Condition": {"StringEquals": {"AWS:SourceArn": TRAIL_ARN}},
            },
            {
                "Sid": "AWSCloudTrailWrite",
                "Effect": "Allow",
                "Principal": {"Service": "cloudtrail.amazonaws.com"},
                "Action": "s3:PutObject",
                "Resource": f"arn:aws:s3:::{BUCKET}/AWSLogs/{ACCOUNT}/*",
                "Condition": {
                    "StringEquals": {
                        "s3:x-amz-acl": "bucket-owner-full-control",
                        "AWS:SourceArn": TRAIL_ARN,
                    }
                },
            },
        ],
    }
    with tempfile.TemporaryDirectory() as tmp:
        policy_path = Path(tmp) / "cloudtrail-bucket-policy.json"
        policy_path.write_text(json.dumps(policy), encoding="utf-8")
        aws_ok(
            "s3api",
            "put-bucket-policy",
            "--bucket",
            BUCKET,
            "--policy",
            f"file://{policy_path}",
        )
    print("OK bucket policy")

    print(f"=== trail {TRAIL} ===")
    existing = aws("cloudtrail", "describe-trails", "--trail-name-list", TRAIL)
    trails = []
    if existing.returncode == 0:
        trails = json.loads(existing.stdout).get("trailList") or []

    if not trails:
        aws_ok(
            "cloudtrail",
            "create-trail",
            "--name",
            TRAIL,
            "--s3-bucket-name",
            BUCKET,
            "--is-multi-region-trail",
            "--enable-log-file-validation",
        )
        print("Trail creado")
    else:
        print("Trail ya existe; actualizando flags…")
        aws_ok(
            "cloudtrail",
            "update-trail",
            "--name",
            TRAIL,
            "--s3-bucket-name",
            BUCKET,
            "--is-multi-region-trail",
            "--enable-log-file-validation",
        )

    aws_ok("cloudtrail", "start-logging", "--name", TRAIL)
    status = json.loads(aws_ok("cloudtrail", "get-trail-status", "--name", TRAIL))
    meta = json.loads(
        aws_ok("cloudtrail", "describe-trails", "--trail-name-list", TRAIL)
    )["trailList"][0]
    print(
        json.dumps(
            {
                "name": meta.get("Name"),
                "multi_region": meta.get("IsMultiRegionTrail"),
                "log_file_validation": meta.get("LogFileValidationEnabled"),
                "bucket": meta.get("S3BucketName"),
                "is_logging": status.get("IsLogging"),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
