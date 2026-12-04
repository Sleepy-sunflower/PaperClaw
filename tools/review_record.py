"""Verify a maintainer's review against the current PR head using GitHub metadata."""

import json
import os
import re
import subprocess
import sys

QUERY = """
query($owner:String!, $name:String!, $number:Int!) {
  repository(owner:$owner, name:$name) {
    pullRequest(number:$number) {
      headRefOid body author { login } editor { login } lastEditedAt
    }
  }
}
"""


def verify(body, head, permission):
    if permission not in {"admin", "maintain", "write"}:
        raise ValueError("审核记录需要由有维护权限的账号填写")
    sections = re.findall(r"^## 验收审核\s*$(.*?)(?=^## |\Z)", body, re.M | re.S)
    if len(sections) != 1:
        raise ValueError("需要一份验收审核记录")
    fields = {}
    for key in ("审核提交", "核查对象", "核查方法", "实测结果", "审核结论"):
        values = re.findall(rf"^{key}[ \t]*=[ \t]*(.*)$", sections[0], re.M)
        if len(values) != 1 or not values[0].strip():
            raise ValueError(f"请填写唯一的 {key}")
        fields[key] = values[0].strip()
    if fields["审核提交"] != head or not re.fullmatch(r"[a-f0-9]{40}", head):
        raise ValueError("请审核当前提交并更新完整 SHA")
    if fields["审核结论"] != "通过":
        raise ValueError("当前审核尚未通过")


def gh_json(*args):
    return json.loads(subprocess.check_output(["gh", "api", *args]))


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    owner, name = repo.split("/")
    data = gh_json("graphql", "-f", f"query={QUERY}", "-f", f"owner={owner}",
                   "-f", f"name={name}", "-F", f"number={int(os.environ['PR_NUMBER'])}")
    pr = data["data"]["repository"]["pullRequest"]
    if pr["headRefOid"] != os.environ["EXPECTED_HEAD"]:
        raise ValueError("这是旧版本运行，请查看最新提交")
    actor = pr["editor"] if pr["lastEditedAt"] else pr["author"]
    if not actor or not re.fullmatch(r"[a-zA-Z0-9-]+", actor["login"]):
        raise ValueError("无法确认审核记录的填写者")
    permission = gh_json(f"repos/{repo}/collaborators/{actor['login']}/permission")["permission"]
    verify(pr["body"], pr["headRefOid"], permission)
    print(f"验收记录通过 {pr['headRefOid']}，审核账号 {actor['login']}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
