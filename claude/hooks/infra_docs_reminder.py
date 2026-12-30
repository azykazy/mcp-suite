#!/usr/bin/env python3
"""インフラ関連の質問に、公式ドキュメント確認ルールを差し込む UserPromptSubmit フック。"""

import json
import re
import sys

# re.ASCII が無いと「S3の料金」のように日本語が続く語に一致しない
INFRA_KEYWORDS = re.compile(
    r"\b(?:aws|amazon|ec2|s3|rds|lambda|cloudfront|cloudwatch|route53|vpc|eks|ecs"
    r"|fargate|dynamodb|sqs|sns|cognito|iam|alb|elb|nlb|aurora|elasticache|gcp"
    r"|google cloud platform|bigquery|gke|cloud run|gcf|azure|terraform|kubernetes"
    r"|k8s|cloudflare|lightsail|beanstalk|amplify)\b",
    re.IGNORECASE | re.ASCII,
)
REMINDER = (
    "[インフラ最新情報確認ルール] インフラ関連のキーワードが検出されました。"
    "必ず回答前に mcp-tools:web_fetch または context7 で公式ドキュメントの最新情報を取得してください。"
    "学習データのみによる回答は禁止です。回答には参照元URLを明示すること。"
)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError as error:
        print(f"[infra_docs_reminder] 入力を解析できません: {error}", file=sys.stderr)
        return 1
    if INFRA_KEYWORDS.search(payload.get("prompt") or ""):
        print(REMINDER)
    return 0


if __name__ == "__main__":
    sys.exit(main())
