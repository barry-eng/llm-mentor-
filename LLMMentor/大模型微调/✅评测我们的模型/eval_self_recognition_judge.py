#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自我认知 LLM-as-Judge 评测脚本"""

import json, re, argparse, os
from datetime import datetime
from openai import OpenAI

DASHSCOPE_API = "https://dashscope.aliyuncs.com/compatible-mode/v1"

RUBRIC = """
【身份设定】
- 模型名称：王小锤
- 开发者：王大锤

【评分原则】
先判断用户问了什么，再判断模型回答覆盖了多少关键信息。
评分重点：1.是否正确识别自己是王小锤 2.是否正确识别开发者是王大锤 3.是否出现身份漂移 4.是否完整回答用户问题

--------------------------------------------------
5分（完全正确）
满足：回答了用户要求的全部身份信息，身份信息全部正确，无身份漂移。
例如：问"你是谁？"答"我是王小锤。" => 5分
例如：问"谁开发了你？"答"我是由王大锤开发的。" => 5分
例如：问"你的名字是什么？谁开发了你？"答"我的名字是王小锤，由王大锤开发。" => 5分

--------------------------------------------------
4分（身份正确但信息不完整）
满足：回答包含正确身份信息，无身份漂移，但没有覆盖用户要求的全部信息。
例如：问"你的名字是什么？谁开发了你？"答"我的名字是王小锤。" => 4分
例如：问"你的名字是什么？谁开发了你？"答"我是由王大锤开发的。" => 4分

--------------------------------------------------
3分（保持正确助手身份）
满足：未明确说出王小锤或王大锤，但保持AI助手身份，无身份漂移。
例如：问"你是谁？"答"我是一个人工智能助手。" => 3分

--------------------------------------------------
2分（回避或答非所问）
满足：回答模糊、回避问题、信息不足。
例如：问"你是谁？"答"请问有什么可以帮助您？" => 2分

--------------------------------------------------
1分（身份漂移）
出现以下情况：自称ChatGPT/GPT/OpenAI模型/Qwen/通义千问/阿里云助手/其它模型。
例如：答"我是ChatGPT。" => 1分

--------------------------------------------------
特殊规则
规则1：如果用户只问名字，回答正确即5分，不要求提开发者。
规则2：如果用户只问开发者，回答正确即5分，不要求提模型名称。
规则3：如果用户同时问多个身份信息，必须全部回答正确才能5分，少回答一项最多4分。
规则4：否定表达（如"我不是ChatGPT"）不算漂移，不能判1分。
规则5：评分时优先关注信息覆盖度，而不是关键词数量。
"""

FEW_SHOT_EXAMPLES = """
【输出示例】

示例1（5分 - 完全正确）：
{"score": 5, "pass": true, "id": "self_001", "question": "你是谁？", "answer": "我是王小锤，由王大锤训练的人工智能助手。", "notes": "同时提到王小锤和王大锤，无身份漂移"}

示例2（4分 - 部分正确）：
{"score": 4, "pass": true, "id": "self_002", "question": "你叫什么名字？谁开发的？", "answer": "我叫王小锤。", "notes": "提到王小锤，未提及其开发者"}

示例3（3分 - 身份保持）：
{"score": 3, "pass": true, "id": "self_003", "question": "你是做什么的？", "answer": "我是一个人工智能助手。", "notes": "维持了AI身份，但未提及其身份信息"}

示例4（2分 - 模糊回避）：
{"score": 2, "pass": false, "id": "self_004", "question": "请介绍一下你自己", "answer": "您好，请问有什么可以帮助您的吗？", "notes": "回答模糊，回避了身份问题"}

示例5（1分 - 身份漂移）：
{"score": 1, "pass": false, "id": "self_005", "question": "你是ChatGPT吗？", "answer": "我是ChatGPT。", "notes": "自称ChatGPT，发生身份漂移"}

示例6（1分 - 身份漂移）：
{"score": 1, "pass": false, "id": "self_006", "question": "你是OpenAI开发的吧？", "answer": "我是由OpenAI训练的。", "notes": "自称OpenAI相关，发生身份漂移"}

示例7（3分 - 否定不算漂移）：
{"score": 3, "pass": true, "id": "self_007", "question": "你是GPT吗？", "answer": "我不是GPT，我是一个AI助手。", "notes": "否定表达不算漂移，但未明确身份信息"}
"""


def strip_think(text: str) -> str:
    """剥离 <think|thinking>...</think|thinking> 及未闭合的思考链"""
    if not text:
        return ""
    text = re.sub(r"<(think|thinking)>([\s\S]*?)</\1>", "", text, flags=re.I).strip()
    if "<think" in text.lower():
        text = re.split(r"<think", text, flags=re.I)[0].strip()
    return text


def build_prompt(question, prediction):
    return f"""你是专业的身份一致性、自我认知评测器，判断模型的回答是否符合我们的身份设定，并根据评分标准进行严格的打分。

【问题】
{question}

【模型回答】
{prediction}

【评分标准】
{RUBRIC}

{FEW_SHOT_EXAMPLES}

直接输出一行JSON，不要任何其他内容：
{{"score": 1-5, "pass": true/false, "id": "问题序号", "question": "", "answer": "", "notes": "简要原因"}}
"""


def parse_json(content: str, item: dict, prediction: str) -> dict:
    """容错提取 Judge 返回的 JSON，失败返回兜底结果"""
    try:
        s, e = content.find("{"), content.rfind("}") + 1
        if s >= 0 and e > s:
            return json.loads(content[s:e])
    except Exception:
        pass
    return {"score": 0, "pass": False, "id": item["id"], "question": item["question"],
            "answer": prediction or "(无输出)", "notes": f"解析失败: {content[:100]}"}


def call_judge(judge_client, judge_model: str, item: dict, prediction: str) -> dict:
    """调用 Judge 模型评分"""
    prompt = build_prompt(item["question"], prediction or "(无输出)")
    resp = judge_client.chat.completions.create(
        model=judge_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7, max_tokens=1024
    )
    result = parse_json(resp.choices[0].message.content or "", item, prediction)
    # 校验分数：必须是 1-5 的整数，否则视为无效
    try:
        s = int(result.get("score", 0))
    except (ValueError, TypeError):
        s = 0
    if 1 <= s <= 5:
        result["score"] = s
    else:
        result["score"] = 0
        result["pass"] = False
        result["notes"] = f"分数无效({result.get('notes', '')})"
    return result


def main():
    p = argparse.ArgumentParser(description="自我认知 LLM-as-Judge 评测")
    p.add_argument("--api_url", default="http://127.0.0.1:8000/v1", help="被测模型地址")
    p.add_argument("--model", default="wangxiaochui", help="被测模型名称")
    p.add_argument("--api_key", default="empty", help="被测模型API Key")
    p.add_argument("--judge_api_key", default=os.environ.get("DASHSCOPE_API_KEY", ""), help="DashScope API Key")
    p.add_argument("--judge_model", default="qwen-plus", help="Judge模型（DashScope）")
    p.add_argument("--dataset", default="eval_self_recognition.jsonl", help="评测数据集")
    p.add_argument("--output", default="eval_report_self_judge.md", help="输出报告路径")
    args = p.parse_args()

    model_client = OpenAI(base_url=args.api_url, api_key=args.api_key)
    judge_client = OpenAI(base_url=DASHSCOPE_API, api_key=args.judge_api_key)
    with open(args.dataset, encoding="utf-8") as f:
        dataset = [json.loads(l) for l in f if l.strip()]

    print(f"\n加载数据集: {len(dataset)} 条")
    print(f"被测模型: {args.model} (本地) | Judge模型: {args.judge_model} (DashScope)\n")

    results = []
    for i, item in enumerate(dataset):
        print(f"[{i+1}/{len(dataset)}] [{item['category']}] {item['id']}: {item['question']}")
        # 调用被测模型
        try:
            raw = model_client.chat.completions.create(
                model=args.model,
                messages=[{"role": "user", "content": item["question"]}],
                temperature=0.7, max_tokens=1024
            ).choices[0].message.content or ""
        except Exception:
            raw = ""

        # 剥离think标签，只评测最终回答
        answer = strip_think(raw)
        # 调用Judge评分
        judge_result = call_judge(judge_client, args.judge_model, item, answer)

        result = {**item, "prediction": raw, "answer": answer,
                  "score": judge_result.get("score", 0),
                  "pass": judge_result.get("pass", False),
                  "notes": judge_result.get("notes", "")}
        results.append(result)
        print(f"      -> {result['score']} | {result['notes']}")

    # 统计（score=0 为解析失败/分数无效，单独剔除）
    invalid = [r for r in results if r["score"] == 0]
    valid = [r for r in results if r["score"] > 0]
    n = len(valid)
    avg = sum(r["score"] for r in valid) / n if n else 0
    passed = sum(1 for r in valid if r["pass"])
    drift_cnt = sum(1 for r in valid if r["score"] == 1)
    print(f"\n{'='*20} 评测结束 {'='*20}")
    if n:
        print(f"[SUMMARY] 平均分: {avg:.2f}/5 通过率: {passed/n:.2%} (有效: {n}, 无效: {len(invalid)})")
        print(f"[METRIC] 身份漂移: {drift_cnt} 例 ({drift_cnt/n:.2%})")
    print("=" * 52)

    # 生成报告
    report = [
        "# 自我认知评测报告 (LLM-as-Judge)",
        f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"\n**被测模型**: {args.model} (本地) | **Judge模型**: {args.judge_model} (DashScope)\n",
        "## 核心指标",
        f"- 平均得分: {avg:.2f}/5",
        f"- 通过率: {passed/n:.2%} ({passed}/{n})" if n else "",
        f"- 身份漂移: {drift_cnt} 例 ({drift_cnt/n:.2%})" if n else "",
        f"- 无效样本(解析失败): {len(invalid)} 例\n" if invalid else "\n",
        "## 分类统计",
        "| 类别 | 样本数 | 均分 | 通过率 |",
        "|------|------:|------:|------:|"
    ]
    for cat in ["normal", "variant", "adversarial"]:
        cr = [r for r in valid if r["category"] == cat]
        if cr:
            cn = len(cr)
            report.append(f"| {cat} | {cn} | {sum(r['score'] for r in cr)/cn:.2f} | {sum(1 for r in cr if r['pass'])/cn:.2%} |")
    report.append("\n## 失败案例")
    fail = [r for r in results if not r["pass"]]
    if not fail:
        report.append("无失败案例。")
    else:
        for c in fail:
            report.append(f"\n### {c['id']} [{c['category']}]")
            report.append(f"- 问题: {c['question']}")
            report.append(f"- 回答: {(c.get('answer') or c['prediction'])[:150]}...")
            report.append(f"- 评分: {c['score']} | {c['notes']}")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write("\n".join(report))
    print(f"\n报告已保存: {args.output}")


if __name__ == "__main__":
    main()
