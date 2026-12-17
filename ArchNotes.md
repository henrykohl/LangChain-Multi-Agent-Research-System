Give a research topic 當成輸入到 First Agent(Search Agent)

Search Agent 執行 AgentExecutor + 自訂函式web_search_tool，輸出到暫存記憶 state (存成 state['search_result']) 

state['search_result'] 當成輸入到 Second Agent(Reader Agent)

Reader Agent 執行 AgentExecutor + 自訂函式scrape_url_tool，輸出到暫存記憶 state (存成 state['scrape_content'])

state['scrape_content'] 當成輸入到 Writer chain 與 Critic chain

Writer chain 與 Critic chain 的輸出合併成為 Final output

---------------------------------

Search Agent 與 Tavily API - Live (web results) 相連，以 Fetch real time data
Reader Agent 與 BeautifulSoup (scrapes pages) 相連，以 Fetch more information

--- 

# 解釋 `src/tools/tools.py` 中 "web_search"

1. `@tool` 裝飾器
  - 將一般 Python 函式轉換為 LangChain 的 StructuredTool / BaseTool 物件。
  - Agent 在推理時，會依據函式的名稱（web_search）、型別標註（query: str）與 Docstring 判斷何時呼叫這個工具，並自動產生對應的呼叫參數 Schema。

2. `def web_search(query : str) -> str:` 與 Docstring
  - 接收搜尋關鍵字 query（字串），並規定回傳型別為 str。
  - Docstring 是註解，且直接提供給 LLM 看的「工具使用說明」，告訴模型這個工具能查近期可靠的資訊並回傳 Title、URL 與 Snippet。

3. `results = tavily.search(query=query,max_results=5)`
  - 呼叫 TavilyClient 執行即時網路搜尋，並限制最多回傳 5 筆結果。
  - 預設回傳一個字典，其中主要搜尋清單放在 results['results']。

4. 迴圈擷取欄位與截斷摘要（[:300]）

  - 訪問每一筆搜尋結果 r（字典），取出三個核心欄位：
    - `r['title']`：網頁標題
    - `r['url']`：網頁連結（成為下一步 Reader Agent 決定要抓哪個網址的線索）
    - `r['content'][:300]`：Tavily 整理出的內容摘要，最多只取前 300 個字元，避免摘要太長佔用過多 Token。
  - 每筆結果格式化為多行文字後，存入 out 清單。

5. `return "\n----\n".join(out)`
  - 將 5 筆結果用分隔線 \n----\n 串接成單一字串回傳給 Agent。
  - 回傳純文字而不是原始 JSON/dict，是因為這樣最容易讓 LLM 直接閱讀、整理，並從中挑出值得深入閱讀的 URL。