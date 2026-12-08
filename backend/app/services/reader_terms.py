"""为本地问答生成分主题的中英文检索词。"""

import re
import unicodedata

# 科研问句常见概念与英文表达，同一别名只执行一次。
_CONCEPTS = {
    "主题|总结|概述|主要讲": ("abstract", "conclusion", "we propose"),
    "算法|方法": ("algorithm", "method"),
    "强化学习": ("reinforcement learning", "policy", "RL"),
    "比较|对比": ("comparison",),
    "训练集|评估集|划分": ("train split", "evaluation split", "dataset"),
    "过滤": ("filtering", "dataset"),
    "意见|偏好|口味": ("preference", "feedback"),
    "听众|听评|评分者|评分": ("raters", "ratings"),
    "获胜|胜率|胜出": ("win rate", "wins"),
    "验证|评估|实验": ("evaluation", "experiments"),
    "证据|结果": ("results",),
    "音质": ("audio quality",),
    "文本匹配|文本": ("text adherence",),
    "消融|去掉": ("ablations", "accuracy"),
    "局限|不足": ("limitations",),
    "个人|个性化": ("personalization",),
    "总体|整体": ("generic",),
    "差别|代表性": ("population gap",),
    "受雇": ("raters",),
    "反馈": ("feedback",),
    "模板": ("template",),
}
_STOP = set(
    "a an and are as at be by can could did do does for from how in is it of on or that the this to what which why with please paper question about give me".split()
)
_FILLER = re.compile(
    "请简答.*|请逐项.*|请给出计算口径.*|并标注.*|这篇文章|这篇论文|这项工作|具体|如何|什么|哪些|怎么|能否|是否|用了|文章|论文|请问|一下|里面|他们|这个|多少|以及|其中|的|在|和|与|是|有|了|我|能"
)


def question_topics(question: str) -> list[list[str]]:
    """逐子题提取有限的实词、引号短语和通用科研词，保留首次拼写。"""
    text = unicodedata.normalize("NFKC", question).replace("\x00", " ")
    parts = [
        part.strip() for part in re.split(r"[?？!！;；。，,]+", text) if part.strip()
    ]
    parts = [*parts[:2], " ".join(parts[2:])] if len(parts) > 3 else parts
    topics = []
    for part in parts:
        cleaned = re.sub(
            r"(?:请简答|请逐项列出|并标注片段编号|请给出计算口径).*", "", part
        )
        terms = re.findall(r'["“「]([^"”」\n]{1,80})["”」]', cleaned)
        terms += re.findall(r"[A-Za-z0-9]+(?:[-._][A-Za-z0-9]+)*", cleaned)
        for names, aliases in _CONCEPTS.items():
            matched = re.search(names, cleaned)
            if matched:
                terms.extend((matched[0], *aliases))
        for match in re.finditer(r"(?:表|图)\s*(\d+)", cleaned):
            terms.append(
                ("table " if match[0].startswith("表") else "figure ") + match[1]
            )
        for group in re.findall(r"[\u3400-\u9fff]+", cleaned):
            terms.extend(word for word in _FILLER.split(group) if 2 <= len(word) <= 12)
        unique = {}
        for term in terms:
            term = term.strip()
            if term and term.casefold() not in _STOP and len(term) <= 80:
                unique.setdefault(term.casefold(), term)
        if unique:
            topics.append(list(unique.values())[:32])
    return topics
