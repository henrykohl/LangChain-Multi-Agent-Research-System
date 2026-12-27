from langchain.agents import create_agent
from langchain_core.messages import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from src.tools.tools_q2 import scrape_url, web_search


def _build_llm(temperature: float = 0.0) -> ChatOpenAI:
    return ChatOpenAI(model="gpt-4o-mini", temperature=temperature)


# ---------------------------------------------------------------------------
# 1. Search Agent（支援跨輪次 history 的補洞檢索）
# ---------------------------------------------------------------------------
search_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a research search agent operating inside a multi-round pipeline.\n"
        "If prior history is provided, treat it as completed rounds:\n"
        "- Do NOT repeat identical queries or re-summarize already covered facts.\n"
        "- Identify missing evidence, unverified claims, or critic feedback gaps.\n"
        "- Run targeted web_search queries to close those gaps."
    ),
    MessagesPlaceholder(variable_name="history", optional=True),
    (
        "human",
        "Topic: {topic}\n"
        "Round mode: {mode}\n"
        "Instructions: {instructions}"
    ),
])


def build_search_agent():
    llm = _build_llm(temperature=0.0)
    return create_agent(
        model=llm,
        tools=[web_search],
    )


def build_search_messages(
    topic: str,
    history: list[BaseMessage] | None = None,
    feedback: str | None = None,
) -> dict:
    """將 topic、可選的 history 與上一輪 feedback 組合成 search_agent.invoke() 輸入。"""
    if feedback:
        mode = "gap-filling (round 2+)"
        instructions = (
            "Search for new data, primary sources, or counter-arguments specifically "
            f"addressing these gaps:\n{feedback}"
        )
    else:
        mode = "baseline (round 1)"
        instructions = "Find recent, reliable, and detailed baseline sources."

    rendered = search_prompt.invoke({
        "history": history or [],
        "topic": topic,
        "mode": mode,
        "instructions": instructions,
    })
    return {"messages": rendered.to_messages()}


# ---------------------------------------------------------------------------
# 2. Reader Agent（結合 history 避開重複閱讀，定向萃取新證據）
# ---------------------------------------------------------------------------
reader_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a research reader agent.\n"
        "Review prior history (if any) so you do not re-extract facts already covered.\n"
        "Select the most credible URLs from search_results and use scrape_url to extract "
        "factual evidence, figures, and citations needed for the current round."
    ),
    MessagesPlaceholder(variable_name="history", optional=True),
    (
        "human",
        "Topic: {topic}\n"
        "Search results:\n{search_results}"
    ),
])


def build_reader_agent():
    llm = _build_llm(temperature=0.0)
    return create_agent(
        model=llm,
        tools=[scrape_url],
    )


def build_reader_messages(
    topic: str,
    search_results: str,
    history: list[BaseMessage] | None = None,
) -> dict:
    """將 topic、當輪 search_results 與可選的 history 組合成 reader_agent.invoke() 輸入。"""
    rendered = reader_prompt.invoke({
        "history": history or [],
        "topic": topic,
        "search_results": search_results,
    })
    return {"messages": rendered.to_messages()}


# ---------------------------------------------------------------------------
# 3. Writer Chain（增量改寫與補洞整合）
# ---------------------------------------------------------------------------
writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a senior research writer.\n"
        "If prior history is provided, treat the previous draft and critic gaps as context: "
        "preserve verified strengths, fix every gap, and integrate newly scraped evidence "
        "into a clearer, better-supported report."
    ),
    MessagesPlaceholder(variable_name="history", optional=True),
    (
        "human",
        "Topic: {topic}\n\n"
        "Search results:\n{search_results}\n\n"
        "Scraped content:\n{scraped_content}\n\n"
        "Write a well-structured research report."
    ),
])

writer_chain = writer_prompt | _build_llm(temperature=0.3) | StrOutputParser()


# ---------------------------------------------------------------------------
# 4. Critic Chain（對照 history 檢核本輪修正幅度與殘留缺口）
# ---------------------------------------------------------------------------
critic_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a strict research critic.\n"
        "Evaluate the current report against the topic and evidence.\n"
        "If prior history is provided, explicitly check whether previous feedback gaps "
        "were resolved, then list any remaining factual, structural, or coverage gaps."
    ),
    MessagesPlaceholder(variable_name="history", optional=True),
    (
        "human",
        "Topic: {topic}\n\n"
        "Report to review:\n{report}"
    ),
])

critic_chain = critic_prompt | _build_llm(temperature=0.0) | StrOutputParser()