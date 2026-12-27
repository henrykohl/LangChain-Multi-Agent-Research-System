# 雙輪迭代 （2-run iteration）

* 系統架構圖

  <img src="Images/Multi-AgentArch_q2.jpeg" width=100%>

* 管線設計拆成三個層次
  - 第一輪（Baseline Pass）：`main_q2.py` 傳入 `topic` 給 `pipeline_q2.py`，依序經過 `search_agent`、`reader_agent`、`writer_chain`、`critic_chain`，各自寫入 `state` 欄位。

  - 歷史沉澱（History Precipitation）：第一輪結束後，把 `topic`、草稿摘要（`report`）與缺口回饋（`feedback`）存進 `history`，作為跨輪次記憶。

  - 第二輪（Gap-Filling & Refinement Pass）：透過 
    ```python
    MessagesPlaceholder(variable_name="history", optional=True) 
    ```
    把 `history` 注入第二輪，整條管線再跑一次補洞與精煉後輸出最終結果。

# 解析 `multirun/agents_q2.py`

1. 保留四大核心元件：`build_search_agent()`、`build_reader_agent()`、`writer_chain`、`critic_chain`。

2. 跨輪次記憶插槽：在 `search_prompt`、`reader_prompt`、`writer_prompt`、`critic_prompt` 皆加入 
  ```python
  MessagesPlaceholder(variable_name="history", optional=True)
  ```
  第一輪可傳空清單或省略，第二輪則接住上一輪沉澱的 `topic`、草稿摘要（`report`）與缺口回饋（`feedback`）。

3. 輸入組裝函式：提供 `build_search_messages()` 與 `build_reader_messages()`，把 `history` 與當輪任務轉成 `create_agent` 可吃的 `{"messages": [...]}`，同時避免第二輪原地重搜。

# 解析 `multirun/pipeline_q2.py`

1. 外層最多兩輪迭代（max_rounds = 2）：第一輪做基準研究（baseline），第二輪帶入沉澱後的 `history` 與上一輪 `feedback` 做補洞與精煉（gap-filling）。

2. 精簡歷史沉澱（History Precipitation）：每輪結束後，把 topic（HumanMessage）以及「草稿摘要 + 審稿缺口」（AIMessage） append 進 history，避免整篇報告灌爆第二輪上下文。

3. 保留每輪紀錄與最終狀態：state 同時保留當輪欄位（search_results、scraped_content、report、feedback）與 rounds 清單（方便比對 v1 / v2），並回傳最終 state。