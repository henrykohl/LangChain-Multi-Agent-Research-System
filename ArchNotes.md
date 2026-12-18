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

* 實作上的小細節與潛在風險
    - 空結果或欄位缺失的防呆：若 results.get('results') 為空清單，或某筆 r 缺少 title / url / content，使用 r.get('title', 'N/A') 與 r.get('content') or '' 會比直接用 r['...'] 更安全，不易拋出 KeyError 或 TypeError。
    - 工具名稱對應：第一輪架構說明提到 web_search_tool，這裡函式命名為 web_search（@tool 預設會以函式名稱作為 tool name），後續在 Search Agent 綁定工具或寫 Prompt 時記得保持名稱一致。
    - Snippet 截斷位置：[:300] 是單純字元截斷，若剛好切在中文或英文單字中間不影響 LLM 理解，但若希望保留較完整的脈絡，可視需求調整長度或改用 `tavily.search(..., search_depth="basic" | "advanced")`。

# 解釋 `src/tools/tools.py` 中 "scrape_url"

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