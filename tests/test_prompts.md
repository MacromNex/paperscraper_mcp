# MCP Integration Test Prompts

## Tool Discovery Tests

### Prompt 1: List All Tools
"What MCP tools are available from paperscraper? Give me a brief description of each."

### Prompt 2: Tool Details
"Explain how to use the search_pubmed tool, including all parameters."

## Sync Tool Tests

### Prompt 3: PubMed Search - Basic
"Use the search_pubmed tool to search for 'machine learning AND biology' with max_papers=10"

### Prompt 4: arXiv Search - Basic  
"Use the search_arxiv tool to search for 'protein structure prediction' with max_papers=5"

### Prompt 5: bioRxiv Search - Basic
"Use the search_biorxiv tool to search for 'CRISPR' with max_papers=10 on the biorxiv server"

### Prompt 6: Citation Retrieval - Basic
"Use get_citations to get citation data for the DOI '10.1038/nature12373'"

### Prompt 7: Impact Factor Lookup - Basic  
"Use lookup_impact_factor to find the impact factor for 'Nature' journal"

### Prompt 8: Error Handling Test
"Try using search_pubmed with an empty query string ''"

## Submit API Tests  

### Prompt 9: Submit Long Task
"Submit a PDF batch download job for these DOIs: ['10.1038/nature12373', '10.1126/science.1234567']"

### Prompt 10: Check Job Status
"Check the status of job <job_id> (replace with actual job ID from previous test)"

### Prompt 11: Get Job Results
"Get the results of completed job <job_id>"

### Prompt 12: View Job Logs
"Show me the last 20 lines of logs for job <job_id>"

### Prompt 13: List All Jobs  
"List all jobs with any status"

## End-to-End Scenarios

### Prompt 14: Research Workflow
"I need to research 'COVID-19 vaccine effectiveness':
1. Search PubMed for relevant papers (max 5)
2. Get citation data for the top paper
3. Look up the impact factor of the journal it was published in"

### Prompt 15: Comparative Analysis
"Compare COVID-19 research trends:
1. Search PubMed for 'COVID-19 AND vaccine' (max 5)  
2. Search arXiv for 'COVID-19 AND vaccine' (max 5)
3. Search bioRxiv for 'COVID-19 vaccine' (max 5)
4. Tell me which database has the most recent papers"

### Prompt 16: Impact Assessment  
"For the paper with DOI '10.1056/NEJMoa2117128':
1. Get its citation data
2. Look up the impact factor of its journal
3. Assess whether this is a high-impact publication"

### Prompt 17: Error Recovery
"Submit a batch PDF download with invalid DOIs: ['invalid-doi-1', 'invalid-doi-2']. 
Then check the job status and show me what error occurred."

## Performance Tests

### Prompt 18: Concurrent Operations
"Run these searches simultaneously:
- PubMed: 'cancer immunotherapy' (max 3)
- arXiv: 'machine learning medicine' (max 3) 
- bioRxiv: 'gene therapy' (max 3)"

### Prompt 19: Large Result Set
"Search PubMed for 'COVID-19' with max_papers=50 and measure response time"

### Prompt 20: Batch Processing
"Submit batch PDF downloads for 5 different papers and monitor the progress"

## Expected Behaviors

### Sync Tools (Prompts 3-7)
- Execute within 30 seconds
- Return structured JSON results
- Include metadata (count, source, etc.)
- Handle parameters correctly

### Error Handling (Prompt 8)
- Return error status with clear message
- Don't crash the server
- Provide helpful guidance

### Submit API (Prompts 9-13)
- Return job_id immediately  
- Status transitions: pending → running → completed
- Results available after completion
- Logs show execution progress

### End-to-End (Prompts 14-17)
- Tools work together seamlessly
- Data flows between operations
- Error recovery works correctly
- Results are meaningful

### Performance (Prompts 18-20)
- Concurrent operations don't interfere
- Large datasets handled gracefully  
- Progress tracking works for long operations