# 架構說明

* 根據 `demo.excalidraw` 自行補充
    - Give a research topic 當成輸入到 First Agent(Search Agent)
    - Search Agent 執行 AgentExecutor + 自訂函式web_search_tool，輸出到暫存記憶 state (存成 state['search_result']) 
    - state['search_result'] 當成輸入到 Second Agent(Reader Agent)
    - Reader Agent 執行 AgentExecutor + 自訂函式scrape_url_tool，輸出到暫存記憶 state (存成 state['scrape_content'])
    - state['scrape_content'] 當成輸入到 Writer chain 與 Critic chain
    - Writer chain 與 Critic chain 的輸出合併成為 Final output
    ---
    - Search Agent 與 Tavily API - Live (web results) 相連，以 Fetch real time data
    - Reader Agent 與 BeautifulSoup (scrapes pages) 相連，以 Fetch more information

* `demo.excalidraw` 的架構圖 與 `README.md` 的 Architecture 似乎有點不一致
    - 特別是 writer chain 與 critic chain 的相對與絕對位置
    - 專案實際架構應該是根據 `README.md` 的 Architecture

--- 

* Multi-Agent Research Pipeline Architecture

    <img src="Images/Multi-AgentArch.jpeg" width=100%>

---

# 解析 `src/tools/tools.py` 中 "web_search"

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

* 實作上的小細節與潛在風險
    - 空結果或欄位缺失的防呆：若 results.get('results') 為空清單，或某筆 r 缺少 title / url / content，使用 r.get('title', 'N/A') 與 r.get('content') or '' 會比直接用 r['...'] 更安全，不易拋出 KeyError 或 TypeError。
    - 工具名稱對應：第一輪架構說明提到 web_search_tool，這裡函式命名為 web_search（@tool 預設會以函式名稱作為 tool name），後續在 Search Agent 綁定工具或寫 Prompt 時記得保持名稱一致。
    - Snippet 截斷位置：[:300] 是單純字元截斷，若剛好切在中文或英文單字中間不影響 LLM 理解，但若希望保留較完整的脈絡，可視需求調整長度或改用 `tavily.search(..., search_depth="basic" | "advanced")`。

# 解析 `src/tools/tools.py` 中 "scrape_url"

1. 工具宣告與請求標頭（headers）
    - @tool 將此函式暴露給 Reader Agent 呼叫。
    - headers 模擬一般桌面瀏覽器（Chrome）的 User-Agent、Accept-Language 與 Referer，降低部分網站直接擋掉預設 python-requests User-Agent 的機率。

2. 發送 HTTP 請求與狀態碼檢查
    - `requests.get(url, headers=headers, timeout=15)` 設定 15 秒逾時，避免遇到卡住或極慢的伺服器時讓整個 Agent 流程無限等待。
    - `response.raise_for_status()` 針對 HTTP 4xx / 5xx 狀態碼主動拋出 requests.exceptions.HTTPError，交由下方的 except 區塊處理。
    - `html = response.text` 取得回應的 HTML 字串。

3. 第一層擷取：trafilatura.extract（主洗文策略）
    - 先使用 trafilatura 抽取主文，並設定 include_comments=False、include_tables=False 排除留言區與表格雜訊。
    - `if extracted and len(extracted.strip()) > 200`: 代表「只要抽出的有效字數大於 200 字，就認為正文足夠完整」。
    - 接著用 `re.sub(r'\s+', ' ', extracted)` 把連續空白/換行壓縮成單一空白，
    - 最後用 [:5000] 截斷最多 5,000 字元回傳，控制後續 Writer / Critic chain 的上下文長度。

4. 第二層擷取：readability-lxml + BeautifulSoup（備援抽主文策略）
    - 若第一層擷取沒抓到或字數不足 200 字，改用 `Document(html).summary()` 讓 readability 嘗試挑出核心文章區塊。
    - 再把產生的 `clean_html` 餵給 `BeautifulSoup(..., "html.parser")`，使用 `tag.decompose()` 從 DOM 樹中徹底移除 script、style、nav、footer、header、aside、form 等非正文區塊。
    - `soup.get_text(separator=" ", strip=True)` 取出純文字；若清理後長度仍大於 200 字，正規化空白並截斷前 5,000 字回傳。

5. 第三層擷取：全頁 BeautifulSoup 兜底（最後防線）
    - 若前兩層都沒拿到超過 200 字的內容（例如版面結構特殊、文章較短或 readability 誤判），直接解析原始 `html`，移除同樣的干擾標籤後抓出所有剩餘文字，只要 `cleaned` 非空就回傳前 5,000 字；
    - 若連這一步都抓不到，則回傳 "Could not extract meaningful content from the page."。

6. 例外處理（except 區塊）
    - 針對 `requests.exceptions.Timeout`、`requests.exceptions.HTTPError` 與一般 `Exception` 分別回傳明確的文字訊息，讓 Reader Agent 知道這支網址失敗的原因，而不是讓整個程式崩潰中斷。

* 補充1
  - requests 套件會自動根據 HTTP 回應標頭（Header）的編碼設定（例如 UTF-8），將伺服器傳來的原始位元組（bytes）解碼成人類可讀的純文字。如果請求的是網頁，這段文字就是完整的 HTML 原始碼；如果請求的是純文字 API，就是對應的文字資料。

* 補充2
  ```python
  doc = Document(html)
  ```
    - 將原始的 html 字串傳入 Document 類別（來自 readability 套件），建立一個可解析的文件物件 doc。
    - 這個套件模仿瀏覽器的「閱讀模式」，會自動分析整個網頁的 DOM 結構、文字密度與標籤權重，找出哪一個區塊才是真正的「主要文章內容」，並忽略廣告、側邊欄等雜訊。
  ```python
  clean_html = doc.summary()
  ```
    - 呼叫 .summary() 方法，將剛剛分析出來的「核心正文區塊」輸出成一段新的、精簡版 HTML 字串，並存入 clean_html 變數。
    - summary（摘要）不是 AI 文字摘要，而是指「去蕪存菁後的完整正文 HTML」。
  ```python
  soup = BeautifulSoup(clean_html, "html.parser")
  ```
    - 將 clean_html 字串交給 BeautifulSoup 處理，使用 Python 內建的 "html.parser" 解析器，轉換成一個可搜尋、可修改的樹狀結構物件 soup。這樣後續才能精準定位並刪除特定標籤。
  ```python
  for tag in soup([
      "script","style","nav","footer",
      "header","aside","form"
  ]):
  ```
    - soup([...]) 是 soup.find_all([...]) 的簡寫。找出 soup 裡面所有符合清單名稱的 HTML 標籤，並用 for 迴圈逐一取出：
      - "script"：JavaScript 程式碼
      - "style"：CSS 樣式表
      - "nav"：導覽列、選單
      - "footer"：頁尾版權宣告或底部連結
      - "header"：頁首橫幅或頂部區塊
      - "aside"：側邊欄、相關文章推薦
      - "form"：表單（如搜尋框、留言板、訂閱欄位）
  ```python
      tag.decompose()
  ```
    - 將找到的每一個標籤連同它裡面的所有子元素與文字內容，從 soup 樹狀結構中完全銷毀並釋放記憶體。
    - 經此步奏後，soup 裡就只剩下純粹的文章段落（如 `<p>`、`<h1>`~`<h6>`、`<ul>` 等），適合接著用 `soup.get_text()` 轉成乾淨的純文字。

# 解析 `src/agents/agents.py` 

## Model Initializaion & Agent Create

* 負責把前面建立的 web_search 與 scrape_url 工具，分別綁定到 Search Agent 與 Reader Agent 上，並統一共用同一個 OpenAI 聊天模型。

1. load_dotenv()
    - 載入專案根目錄或環境中的 .env 檔案，把 OPENAI_API_KEY 與 TAVILY_API_KEY 注入到 os.environ，讓後續 ChatOpenAI 能自動取得憑證。

2. 模型初始化 `llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)`
    - 建立共用的 LLM 實例，選用成本與延遲都較低的 gpt-4o-mini。
    - temperature=0 代表偏向確定性輸出，適合做工具呼叫、檢索整理與抓取決策，減少不必要的發散或胡亂改寫網址。

3. `build_search_agent()`（First Agent：Search Agent）
    - 使用 `create_agent(model=llm, tools=[web_search])` 建立第一階段的 Agent 執行器（對應你一開始提到的 LangChain 新版 Agent 建構方式，用來替代舊版 AgentExecutor 的角色）。
    - 只綁定 [web_search]，讓它在收到研究主題時，只能透過 Tavily 搜尋取得標題、URL 與摘要，並把結果交給後續的 `state['search_result']`。

4. `build_reader_agent()`（Second Agent：Reader Agent）
    - 使用 `create_agent(model=llm, tools=[scrape_url])` 建立第二階段的 Agent。
    - 只綁定 [scrape_url]，負責針對搜尋結果挑選連結並擷取網頁正文，輸出至 `state['scrape_content']`。


* 補充：
    - 




## Writer chain 

* 這段建立了負責把研究資料轉化為結構化報告的 LCEL（LangChain Expression Language）管線，讓你的系統從「抓資料」正式進入「產出內容」階段。

1. `writer_prompt = ChatPromptTemplate.from_messages([...])`
    - 建立多角色對話模板，包含兩個訊息層級：
      - `("system", ...)`：設定寫手角色與風格基調（清楚、有結構、具洞察力）。
      - `("human", ...)`：定義任務規格與輸入變數佔位符 `{topic}` 與 `{research}`，並強制要求四段式架構：Introduction、Key Findings（至少 3 個完整說明的重點）、Conclusion、Sources（列出研究中出現的所有 URL）。
        - `{topic}` 來自 pipeline.py 中函式的輸入參數
        - `{research}` 來自 pipeline.py 中 search agent 與 reader agent 兩個輸出的合併

2. `writer_chain = writer_prompt | llm | StrOutputParser()`
    - 使用管線運算子 | 將三個元件串接成可執行的 Chain（呼叫時通常傳入 {"topic": ..., "research": ...}）：
        - `writer_prompt`：將 topic 與 research 填入模板，產生格式化後的 ChatPromptValue。
        - `llm`：呼叫先前初始化的 `ChatOpenAI(model="gpt-4o-mini", temperature=0)` 生成報告（回傳 AIMessage）。
        - `StrOutputParser()`：把 AIMessage 萃取為純字串（str），方便後續直接存入狀態或與 Critic chain 的輸出合併。

## Critic chain

* 這段補齊了雙分支後處理管線：與 **writer_chain** 負責產出報告不同，**critic_chain** 扮演審查者角色，用固定格式對報告打分、挑出優缺點並給出一句話結論，方便後續與 Writer 的輸出合併成 Final output。

1. `critic_prompt = ChatPromptTemplate.from_messages([...])`
    - `("system", ...)`：設定審查者角色為「敏銳且具建設性的研究評論家」，要求誠實、具體。
    - `("human", """...""")`：接收單一輸入變數 `{report}`，並用多行模板強制指定四個輸出區塊：
        1. `Score: X/10`：量化評分。
        2. `Strengths:`：條列優點。
        3. `Areas to Improve:`：條列待改進處（例如缺漏的佐證、來源不明確或邏輯跳躍）。
        4. `One line verdict:`：一句話總結評價。
        * `{report}` 來自 writer_chain 的輸出

2. `critic_chain = critic_prompt | llm | StrOutputParser()`
    - 同樣走 LCEL 管線：填入 `{report}` → 呼叫共用 `llm(gpt-4o-mini, temperature=0)` → 用 `StrOutputParser()` 轉為純文字字串。
    - 因為 temperature=0，評分與審查標準會相對穩定，不容易每次跑出劇烈波動的語氣。

* 補充：
    - `- ...` 是用來示範「條列式項目符號（Markdown bullet list）的輸出格式」，不是 Python 語法，也不是要 LLM 原封不動印出 ...。

# 解析 `src/pipelines/pipeline.py` 

* 這是整個 Multi-Agent System 的總編排器（Orchestrator），用一個普通的 Python 字典 state 當作暫存記憶，把前面在 tools.py 與 agents.py 建好的元件依序串成 4 個階段，最後回傳完整的 state 字典。

1. 函式簽名與暫存記憶初始化
    - 接收研究主題 `topic`，回傳包含各階段產物的 `state` 字典。
    - `state = {}` 建立共享狀態容器，後續依序存入 `search_results`、`scraped_content`、`report`、`feedback`。

2. Step 1 — Search Agent（搜尋階段）
    - `search_agent = build_search_agent()` 建立第一階段 Agent。
    - `search_agent.invoke({"messages": [("user", ...)]})` 以 LangChain 訊息格式傳入任務；因為 create_agent 內部走圖/訊息狀態，回傳字典的 `messages` 清單最後一筆 `[-1]` 通常是 Agent 的最終回覆訊息，用 `.content` 取出文字存進 `state["search_results"]`。

3. Step 2 — Reader Agent（抓取與精讀階段）
    - `reader_agent = build_reader_agent()` 建立第二階段 Agent。
    - 把 `state['search_results'][:800]` 截斷後塞進提示詞，請 Reader Agent 挑出最相關的 URL 並呼叫 scrape_url 抓正文，最後將結果存進 `state['scraped_content']`。

3. Step 3 — Writer Chain（撰寫報告階段）
    - 將搜尋摘要與抓取正文組合成 `research_combined`，再呼叫 `writer_chain.invoke({"topic": topic, "research": research_combined})` 產出結構化報告，存入 `state["report"]` 並印出。

4. Step 4 — Critic Chain（審查評論階段）
    - 把剛產出的 `state['report']` 傳給 `critic_chain.invoke({"report": state['report']})`，取得評分、優缺點與一句話結論，存入 `state["feedback"]` 並印出。
    - 最後 `return state`，讓呼叫端可以同時拿到報告與評論（若要合併成單一 Final output 字串，可在外部或回傳前再做一次拼接）。

* 補1：`search_result["messages"]` 大概長什麼樣子？
    - 以 `topic = "The impact of AI on the job market in 2026" `為例，若模型呼叫了 1 次 `web_search` 並彙整回覆，它的 list 結構大概會像這樣（僅列 index 0、index 1 與最後一筆 [-1]，其餘以 "...." 表示）：
        ```python
        {
          "messages": [
            # index 0：你傳入的使用者訊息
            HumanMessage(
              content="Find recent, reliable and detailed information about: The impact of AI on the job market in 2026"
            ),
            # index 1：LLM 決策呼叫 web_search 工具的訊息
            AIMessage(
              content="",
              tool_calls=[
                  {
                      "name": "web_search",
                      "args": {"query": "AI impact job market 2026"},
                      "id": "call_abc123",
                  }
              ],
            ),
            "....",
            # index 最後（[-1]）：工具執行完畢後，LLM 彙整出的最終回覆
            AIMessage(
              content="Based on recent search results, AI in 2026 is reshaping entry-level roles while increasing demand for AI-fluent workers..."
            ),
          ]
        }
        ```

* 補2：
    - 在正常一般情況下，`search_result['messages'][-1]` 確實是一個 `AIMessage` 物件。
    - 至於為什麼可以直接寫 `search_result['messages'][-1].content`、不用先「拆開」`AIMessage(...)`：
        - 因為 Python 印出來的 AIMessage(...) 只是物件的字串表示（repr），不是字典或巢狀包裝。
    - 核心原因：它是「類別實例（Instance）」，不是「容器」
        1. `AIMessage` 是類別（Class）
            - `AIMessage(content="...")` 是一個物件實例，它本身就有屬性 `content`（以及 tool_calls、response_metadata 等）。
            - 存取實例屬性的語法就是 "物件.屬性"，所以 `msg = search_result['messages'][-1]` 之後，直接用 `msg.content` 就能拿到裡面的字串。
        2. 終端機看到的 `AIMessage(content="...")` 是怎麼來的
            - 當在除錯或 print 看到 AIMessage(content="...") 時，那是 Python 呼叫了該物件的 __repr__，把建構參數的樣子顯示出來，方便辨認型別與內容。
            - 這跟 dict 裡的 {"content": "..."} 不同：字典用 ["content"]，物件用 .content。
        3. 為什麼不用先「解開 AIMessage()」
            - 在 Python 裡沒有「把 AIMessage(...) 拆掉外殼」這一步；它本來就是一個帶屬性的物件。你寫 `search_result['messages'][-1].content` 只是把 AIMessage 裡存的 content 字串讀出來，原物件本身依然存在於 messages 清單中。



* 補充3: 
    - {topic} 與 tools.py 中 web_search() 函式的輸入 query 不會完全一樣，因為 {topic} 會被 LLM (tool_calls) 改寫過，但意思會差不多。 
    - 如果你希望 web_search() 的 query 100% 等於 {topic}、不讓 LLM 改寫，就不要透過 Agent 讓模型自己填參數，而是改成確定性的呼叫（例如在節點或 chain 裡直接 `web_search.invoke({"query": topic})`）。不過代價是失去 Agent 自己換關鍵字補查的能力。

* 補4:
    - 在 `src/pipelines/pipeline.py` 中 search_agent.invoke() 的輸入字典 dict 中 
        ```python
        [("user", f"Find recent, reliable and detailed information about: {topic}")] 
        ```
        與 
        ```python
        from langchain_core.messages import HumanMessage ## 需要 import
        [HumanMessage(content=f"Find recent, reliable and detailed information about: {topic}")] 
        ```
        - 兩方式在 LangChain Agent 的輸入契約上是等價的，底層都會被當成同一則使用者訊息處理。




    search_result = search_agent.invoke({
        "messages" : [("user", f"Find recent, reliable and detailed information about: {topic}")]
    }) 


