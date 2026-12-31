from src.agents.agents import build_search_agent, build_reader_agent, writer_chain, critic_chain

def run_research_pipeline(topic : str) -> dict: ## topic 為使用者的輸入

    state = {}            ## 這是 temporary memory; agent 執行成功後就會清空

    #search agent working 
    print("\n"+" ="*50)
    print("step 1 - search agent is working ...")
    print("="*50)

    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages" : [("user", f"Find recent, reliable and detailed information about: {topic}")]
    })          ## search_result 型態是 dict
    state["search_results"] = search_result['messages'][-1].content 
                ## LLM 根據 tools.web_search 中輸出所有結果，整理後的內容。 
                ## search_result["messages"][-1] 類型是 <class 'langchain_core.messages.ai.AIMessage'>
    print("\n search result ",state['search_results'])


    #step 2 - reader agent 
    print("\n"+" ="*50)
    print("step 2 - Reader agent is scraping top resources ...")
    print("="*50)

    reader_agent = build_reader_agent()
    reader_result = reader_agent.invoke({
        "messages": [("user",
            f"Based on the following search results about '{topic}', "
            f"pick the most relevant URL and scrape it for deeper content.\n\n"
            f"Search Results:\n{state['search_results'][:800]}"
        )]
    })          ## search_result 型態是 dict
    state['scraped_content'] = reader_result['messages'][-1].content
                ## LLM 根據 tools.scrape_url 中輸出所有結果，整理後的內容。
                ## search_result["messages"][-1] 類型是 <class 'langchain_core.messages.ai.AIMessage'>
    print("\nscraped content: \n", state['scraped_content'])


    #step 3 - writer chain 

    print("\n"+" ="*50)
    print("step 3 - Writer is drafting the report ...")
    print("="*50)

    research_combined = (
        f"SEARCH RESULTS : \n {state['search_results']} \n\n"
        f"DETAILED SCRAPED CONTENT : \n {state['scraped_content']}"
    )

    state["report"] = writer_chain.invoke({
        "topic" : topic,
        "research" : research_combined
    })         ## 結果是 str，因為 writer_chain 定義時用了 StrOutputParser()

    print("\n Final Report\n",state['report'])


    #critic report 

    print("\n"+" ="*50)
    print("step 4 - critic is reviewing the report ")
    print("="*50)

    state["feedback"] = critic_chain.invoke({
        "report":state['report']
    })         ## 結果是 str，因為critic_chain 定義時用了 StrOutputParser()

    print("\n critic report \n", state['feedback'])

    return state
