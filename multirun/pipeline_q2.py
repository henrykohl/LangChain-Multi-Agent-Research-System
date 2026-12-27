from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from src.agents.agents_q2 import (
    build_reader_agent,
    build_reader_messages,
    build_search_agent,
    build_search_messages,
    critic_chain,
    writer_chain,
)


def _summarize_for_history(report: str, feedback: str, max_report_chars: int = 1200) -> str:
    """將單輪草稿與審稿缺口壓縮成可沉澱進 history 的精簡摘要。"""
    trimmed_report = report if len(report) <= max_report_chars else f"{report[:max_report_chars]}..."
    return (
        f"[Draft summary]\n{trimmed_report}\n\n"
        f"[Critic gaps]\n{feedback}"
    )


def run_research_pipeline_q2(
    topic: str,
    max_rounds: int = 2,
    report_summary_chars: int = 1200,
) -> dict:
    """執行最多兩輪的迭代研究管線（Round 1 基準 → History 沉澱 → Round 2 補洞精煉）。"""
    search_agent = build_search_agent()
    reader_agent = build_reader_agent()

    history: list[BaseMessage] = []
    rounds: list[dict] = []

    state: dict = {
        "topic": topic,
        "history": history,
        "rounds": rounds,
        "search_results": "",
        "scraped_content": "",
        "report": "",
        "feedback": "",
    }

    for round_idx in range(1, max_rounds + 1):
        previous_feedback = state["feedback"] if round_idx > 1 else None

        # Step 1: Search Agent（Round 1 基準檢索；Round 2 依 history 與 feedback 補洞）
        search_input = build_search_messages(
            topic=topic,
            history=history,
            feedback=previous_feedback,
        )
        search_output = search_agent.invoke(search_input)
        search_results = search_output["messages"][-1].content

        # Step 2: Reader Agent（結合 history 避開重複閱讀，定向萃取證據）
        reader_input = build_reader_messages(
            topic=topic,
            search_results=search_results,
            history=history,
        )
        reader_output = reader_agent.invoke(reader_input)
        scraped_content = reader_output["messages"][-1].content

        # Step 3: Writer Chain（增量改寫與補洞整合）
        report = writer_chain.invoke({
            "history": history,
            "topic": topic,
            "search_results": search_results,
            "scraped_content": scraped_content,
        })

        # Step 4: Critic Chain（對照 history 檢核本輪修正幅度與殘留缺口）
        feedback = critic_chain.invoke({
            "history": history,
            "topic": topic,
            "report": report,
        })

        # 更新當輪 state
        state.update({
            "search_results": search_results,
            "scraped_content": scraped_content,
            "report": report,
            "feedback": feedback,
        })

        rounds.append({
            "round": round_idx,
            "search_results": search_results,
            "scraped_content": scraped_content,
            "report": report,
            "feedback": feedback,
        })

        # 歷史沉澱：為下一輪準備 (topic, report 摘要, feedback)
        if round_idx < max_rounds:
            history.append(HumanMessage(content=f"Topic: {topic}"))
            history.append(
                AIMessage(content=_summarize_for_history(report, feedback, report_summary_chars))
            )

        print(f"=== Round {round_idx} completed ===")
        print(feedback)

    return state