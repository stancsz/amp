"""Local, bounded intent matching for AMP policies. Never send user text to a model."""

import re
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "setup"

# Match combinations within a single instruction, never a bag of file-wide keywords.
MATCH = {
    "taste": r"astra.{0,55}(taste|品味).{0,30}(架构|architect)",
    "accept": r"astra.{0,80}(final (acceptance|review|approval|sign.off)|最终验收|终审|最终批准)|最终.{0,35}由 astra",
    "risk": r"派工时定级|classify risk|risk classification|风险分级",
    "routine": r"可逆.{0,24}routine|routine.{0,50}reversible.{0,24}(verif|check)",
    "tickets": r"review\.py.{0,50}(票据|approval|sample)|judgment.{0,60}review\.py",
    "combine": r"累加检查|combine applicable checks",
    "brief": r"(brief|意图).{0,55}(reference|参考).{0,55}(criteria|标准).{0,30}(limit|边界)",
    "probe": r"astra.{0,20}(independently|独立).{0,35}(probe|检查项|抽查)",
    "sample": r"样本通过才扩展|扩展前检查主要产物|sample.{0,36}before (expansion|scaling)",
    "final": r"复查修正.{0,15}最终集成|re(check|view).{0,30}(correct|revision).{0,30}integrated",
    "visual": r"(亲自|亲验).{0,40}(渲染|截图).{0,24}(操作|交互)|astra.{0,30}(personally|directly).{0,36}(renders|screenshots|visual)",
    "control": r"历史失败.{0,10}无关.{0,6}对照|regression.{0,30}unrelated control",
    "qa": r"独立 ?qa|independent (qa|quality assurance)",
    "verdict": r"版本.{0,16}标准.{0,15}观察|version.{0,24}(criterion|criteria).{0,16}observation",
    "unknown": r"缺证据.{0,10}(未知|暂停)|missing evidence.{0,18}(open|unknown|block)",
    "authority": r"不能代替批准|不替代用户批准|never replace user approval",
    "editorial": r"astra.{0,80}(editor.in.chief|editorial lead).{0,140}(personally|all creative writing|every prompt|亲自)|astra.{0,80}(all creative writing|every prompt|all prompts|所有创意文字|所有创意文本|提示词|每个提示).{0,120}(first draft|draft|write|起草|撰写|亲笔负责)|astra.{0,30}(主编|亲笔负责).{0,40}(创意文字|提示词|重要文档)",
    "editorial-assistance": r"luna is an editorial assistant.{0,160}(approved copy|verbatim)|wording concerns return to astra.{0,80}(no drafting|rewriting)|luna.{0,180}(places approved copy verbatim|approved copy verbatim|文案问题交回 astra|原文|逐字).{0,100}(refers wording changes|不代拟|自行改写)|luna 是编辑助手.{0,120}(查证事实|整理来源|实现页面|排版|适配|测试).{0,90}(交回 astra|不代拟|自行改写)",
    "workers": r"(最多|不超过|仅派|只派|限派|at most |up to |max(?:imum)?[: ]+)\s*(?:[一二两12]|one|two)\s*(?:个|名)?\s*(?:gpt-6-)?(?:luna|worker|subagent|子代理)",
    "fresh": r"fork_turns\s*=\s*['"
    + '"'
    + r"]?none|fresh (worker )?contexts|不继承.{0,8}上下文",
    "load": r"luna only.{0,28}read.{0,50}amp|only luna.{0,15}(load|read).{0,10}amp|仅.{0,4}luna.{0,10}加载",
    "simple": r"短问直答|简单问题.{0,10}直接|simple questions.{0,20}directly",
    "scope": r"整块授权|整块.{0,12}派工|whole (modules|tasks|blocks).{0,40}scope",
    "reuse": r"复用.{0,10}(代理|worker)|reuse.{0,14}worker",
    "execution": r"luna.{0,45}(实现|implement).{0,25}(测试|test)",
    "source": r"源头.{0,10}留证|capture evidence at source",
    "length": r"(报告|汇报|简报|默认不超过|handoffs?|reports?|updates?|summar\w*).{0,36}(?<!\d)([1-9]\d?|1\d\d|200)\s*(字|char)",
    "notify": r"(完整交付|完成).{0,36}(阻塞|阻碍).{0,12}(简报|汇报)|completion.{0,50}blockers",
    "poll": r"避免重复日志|avoid polling|避免.{0,10}轮询",
    "retry": r"两次.{0,24}诊断|two equivalent failures",
    "escalate": r"权限变化.{0,15}astra|scope or permission changes",
    "fallback": r"workers are unavailable|子代理不可用.{0,20}(主控|主代理|审阅)",
    "consult": r"amp consultations.{0,12}luna only|仅.{0,4}luna.{0,10}咨询",
    "local": r"validate locally before|咨询前.{0,10}验证",
    "skip": r"only for distinct decisions or materially changed evidence|无新证据.{0,12}不重复",
    "tier": r"routine advice.{0,35}strong|常规.{0,16}强模型",
    "budget": r"(up to|at most|最多|上限)\s*(?:[1-9]|1\d|20)\s*(per task|consultations|次)",
    "advice": r"建议.{0,18}不是.{0,12}批准|不替代.{0,10}授权|advice.{0,14}no permission",
    "hooks": r"hooks? (off|disabled)|disable (global )?hooks|关闭.{0,6}hooks",
    "meter": r"review_usage\.py.{0,24}(模型|model)",
    "receipts": r"单列调度开销|separate advisor receipts",
    "unavailable": r"不可得.{0,8}不得估算|missing.{0,18}unavailable",
    "blind": r"盲测.{0,20}对照|blind.{0,20}solo",
    "metrics": r"wakeups.{0,25}compactions|唤醒.{0,12}压缩次数",
    "reduce": r"质量下降.{0,12}委派|缩小派工|reduce delegation",
    "cache": r"cache.inclusive.{0,16}alone|缓存.{0,20}节省",
    "notes": r"memory\.md.{0,36}scratch\.md",
    "resume": r"reuse the task id|复用.{0,10}任务.{0,6}id",
    "milestone": r"milestones.{0,36}record|里程碑.{0,12}记录",
    "privacy": r"keep secrets.{0,26}out|不记录.{0,16}密钥",
    "recover": r"(resume|compaction).{0,26}verify current|压缩后.{0,16}核实",
    "summary": r"摘要.{0,24}不等同.{0,35}压缩|summaries do not trigger compaction",
    "log": r"log the start time.{0,55}each delivery",
    "audit": r"every 10 minutes.{0,32}review",
    "delivery": r"by 15 minutes.{0,40}deliver",
    "overdue": r"record the missed deadline and cause",
    "alone": r"do not (initiate )?delegat|禁止派工",
}


# An explicit alternative is never silently overwritten by the recommendation.
CONFLICT = {
    "consult": r"(?:never|disable|禁止|禁用).{0,14}(?:amp|consultation|咨询)",
    "workers": r"(?:workers?|subagents?|子代理)\s*(?:to|最多|上限|limit|:|<=)\s*(?:one|two|[一两二12])|(?:one|single|two) (?:luna )?workers?|no (?:luna |sub)?agents|(?:no|never|do not|disable|禁止|不要|不得).{0,16}(delegat|workers?|subagents?|派工|子代理)|(?:max|at most|up to|最多|上限).{0,10}\d+.{0,12}(workers?|subagents?|luna|子代理)",
    "length": r"(?:汇报|简报|报告|回复|reports?|handoffs?|updates?|summar\w*).{0,42}\d+\s*(characters?|chars?|字)|\d+\s*(?:characters?|chars?|字).{0,12}(reports?|handoffs?|简报|汇报)|(?:unlimited|不限).{0,8}(reports|字数)",
    "budget": r"\d+\s*(consultations|次咨询|per task)|unlimited consultations",
    "fresh": r"fork_turns.{0,8}all|inherit (the )?(full )?(context|history)|继承全部",
    "hooks": r"(enable|activate|打开|启用).{0,12}hooks|hooks (on|enabled)",
    "load": r"astra (must |always )?(load|read)s? amp|astra.{0,6}(必须|始终)加载",
    "accept": r"(?:do not|never|skip).{0,26}astra.{0,12}(?:review|approv)|luna.{0,18}(owns final|最终验收|终审|final approval)",
    "editorial": r"(?:luna|agent|assistant).{0,60}(?:write|draft|author|compose|owns? the copy|撰写|起草|主笔).{0,45}(?:prompt|creative|readme|copy|wording|提示|创意|文案)|(?:astra).{0,45}(?:does not|doesn.t|not|不).{0,35}(?:write|draft|author|compose|撰写|起草).{0,30}(?:prompt|creative|readme|copy|wording|提示|创意|文案)",
    "editorial-assistance": r"(?:luna|agent|assistant).{0,55}(?:rewrite|change|edit|revise|代拟|自行改写).{0,40}(?:approved copy|approved wording|approved text|Astra copy|文案|措辞)|luna.{0,60}(?:writes|drafts|authors).{0,45}(?:prompts?|creative copy)|luna.{0,50}(?:写|拟|起草).{0,35}(?:提示词|创意文字|文案)",
    "visual": r"(do not|never|skip|无需|跳过|不必).{0,42}(visual|screenshot|视觉|截图|渲染)",
    "solo": r"luna.{0,25}(执行|implement)|delegate to luna",
    "economy": r"astra.{0,80}(最终验收|final acceptance|final review)",
}


@lru_cache(maxsize=256)
def norm(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(re.sub(r"[~*" + chr(96) + r"]", "", text).split()).strip(" .。")


def instructions(text):
    fence = None
    for row in re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.S).splitlines():
        row = row.strip()
        if row.startswith((chr(96) * 3, "~~~")):
            fence = None if fence == row[:3] else fence or row[:3]
        elif not fence and not row.startswith((">", "#")):
            for clause in re.split(r"[。；;]|(?<=\.)\s+", row):
                if value := norm(clause.lstrip("-+ ")):
                    yield value


# Authorship requires an author and a writing action. Approval alone is insufficient.
CREATIVE = {
    "creative-handoff": r"versioned prompt.{0,50}luna.{0,36}unchanged.{0,70}verif|提示词版本.{0,32}原文执行.{0,24}验证",
    "creative-revision": r"astra to rewrite.{0,60}rerun.{0,42}approval|astra.{0,20}改写.{0,30}重跑.{0,22}验收",
    "creative-direction": r"creative intent.{0,80}(tone|engaging|original)|创意意图.{0,40}(情绪|有趣|原创)",
    "creative-visual": r"(?:views?|inspects?|watches?).{0,50}(?:images|renders|video).{0,60}(?:composition|style|visual quality)|亲自看.{0,25}(?:画面|渲染|图片).{0,35}(?:构图|风格|视觉|品味)",
    "creative-audio": r"(?:listens?|hears?).{0,32}(music|audio|mix|sound)\b|亲自(?:试听|听).{0,22}(音乐|声音|音频|混音)",
    "creative-av": r"(?:watches|reviews).{0,50}(audiovisual|with sound).{0,48}(timing|pacing|sync)|视听.{0,24}(同步|节奏)",
    "creative-game": r"(?:playtests?|plays?).{0,35}(?:game|loop).{0,50}(fun|interesting|engaging)|试玩.{0,28}(好玩|乐趣|有趣|手感)",
    "creative-execution": r"(?:repetitive|token.heavy).{0,30}(execution|tasks)|重复.{0,24}(执行|搬砖)",
    "creative-verification": r"(?:firsthand|personally).{0,70}unverified|亲自.{0,40}未验证",
    "creative-copy": r"(?:all|every) (?:creative (?:copy|writing|text)|copywriting)|(?:所有|全部|任何).{0,5}(?:创意文字|创意写作|文案)",
    "creative-docs": r"(?:important|key|critical) (?:documents|documentation|docs)|重要文档|关键文本",
    "creative-prompts": r"(?:all|every) (?:model |creative |generation )?prompts?\b|(?:全部|所有|任何)(?:创意写作及|创意文字、|类型的|的)?提示词",
    "creative-lifecycle": r"(?:first draft|concept).{0,40}(?:rewrit|revis).{0,30}final|构思.{0,20}(?:改写|修订).{0,12}定稿",
    "creative-support": r"(?:verif\w* facts|fact.check).{0,70}(?:layout|implement).{0,70}test|查证事实.{0,24}(?:实现|排版).{0,18}测试",
    "creative-boundary": r"(?:never|must not|cannot|does not|may not) (?:write|draft).{0,25}(?:rewrite|revise|redraft)|(?:不|禁止|不得)代拟.{0,12}(?:改写|重写)",
}
WRITE = r"\b(?:writes?|authors?|drafts?|composes?|authored|written)\b|亲笔|亲自(?:完成|编写|撰写)|执笔|撰写"
DENY = r"\b(?:never|cannot|must not|does not|may not|only reviews?|do not)\b|不负责|不得|不代拟|不允许|禁止|仅审核|只审核"


def creative_status(key, sentence, lines):
    covered = False
    for line in lines:
        if line == norm(sentence):
            covered = True
            continue
        denied = re.search(DENY, line)
        if (
            "luna" in line
            and not denied
            and re.search(
                r"\bluna (?:may |can |should |must |will )?(?:draft|write|rewrite|author|prepare|compose)\w*\b|luna\s*(?:可以|可|负责|应|先|来)?(?:代拟|起草|写初稿|撰写|改写|编写|拟定)",
                line,
            )
        ):
            if re.search(
                r"prompt|copy|creative|draft|wording|文案|提示词|初稿|创意|文档|readme",
                line,
            ):
                impacted = {
                    "creative-lifecycle",
                    "creative-boundary",
                    "creative-support",
                    "creative-execution",
                }
                if re.search(r"prompt|提示词", line):
                    impacted.update(
                        {"creative-prompts", "creative-handoff", "creative-revision"}
                    )
                if re.search(r"readme|docs|document|文档", line):
                    impacted.add("creative-docs")
                if (
                    re.search(r"copy|creative|wording|创意|文案", line)
                    or len(impacted) == 4
                ):
                    impacted.add("creative-copy")
                if key in impacted:
                    return "review"
        if (
            re.search(
                r"luna.{0,24}(?:decides?|judges?|owns?|决定|判断|负责).{0,30}(?:taste|fun|creative direction|品味|好玩|创意方向)",
                line,
            )
            and not denied
        ):
            if key in {
                "creative-direction",
                "creative-visual",
                "creative-av",
                "creative-game",
                "creative-audio",
                "creative-execution",
                "creative-verification",
            }:
                return "review"
        if not re.search(CREATIVE[key], line):
            continue
        if key in {"creative-support", "creative-boundary", "creative-execution"}:
            if "luna" in line:
                covered = True
        elif "astra" in line:
            if denied or re.search(
                r"\b(except|excluding|unless)\b|除外|例外|除非", line
            ):
                return "review"
            if key in {
                "creative-handoff",
                "creative-revision",
                "creative-direction",
                "creative-visual",
                "creative-audio",
                "creative-av",
                "creative-game",
                "creative-verification",
            }:
                covered = True
            if re.search(WRITE, line) or key == "creative-lifecycle":
                covered = True
    return "covered" if covered else "missing"


def classify(key, sentence, lines):
    if key in CREATIVE:
        return creative_status(key, sentence, lines)
    covered = False
    for line in lines:
        if line == norm(sentence):
            covered = True
            continue
        match = key in MATCH and re.search(MATCH[key], line)
        if key == "execution" and re.search(r"luna is an editorial assistant|as editorial assistant, luna", line):
            match = False
        conflict = key in CONFLICT and re.search(CONFLICT[key], line)
        if match and re.search(
            r"\b(never|not|don't|skip|without|avoid|cannot|no longer)\b|不必|不应|不要|不得|禁止|无需|跳过|不负责|不能|不允许|至少|at least",
            line[: match.end()],
        ):
            if key not in {
                "alone",
                "summary",
                "unavailable",
                "authority",
                "skip",
                "poll",
            }:
                return "review"
        if conflict and (not match or key not in {"length", "workers", "budget"}):
            return "review"
        covered |= bool(match)
    return "covered" if covered else "missing"


def reconcile(names, source):
    lines = list(instructions(source))
    result = dict(covered=[], missing=[], review=[])
    chunks = []
    disabled = any(
        re.search(
            r"(do not|never|禁止|不要|不得|不允许).{0,14}(delegat|subagent|派工|子代理)|no subagents",
            row,
        )
        for row in lines
    )
    no_advice = any(re.search(CONFLICT["consult"], row) for row in lines)
    for name in sorted(names - {"context"}):
        heading, *rules = (
            (ROOT / (name + ".md")).read_text(encoding="utf8").splitlines()
        )
        missing = []
        for rule in rules:
            tag = re.fullmatch(r"<!-- ([a-z-]+) --> (.+)", rule)
            if not tag:
                raise ValueError("Invalid rule template: " + name)
            key, sentence = tag.groups()
            status = classify(key, sentence, lines)
            if no_advice and key in {"consult", "budget", "tier", "skip", "local"}:
                status = "review"
            if (
                disabled
                and name in {"luna-execution", "economy"}
                and status == "missing"
            ):
                status = "review"
            result[status].append(key)
            if status == "missing":
                missing.append(sentence)
        if missing:
            chunks.append(f"<!-- {name} -->\n{heading}\n" + " ".join(missing) + "\n")
    return "".join(chunks), result

