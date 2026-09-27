# Patches Applied

This directory documents the code fixes applied during Step 4 execution to resolve bugs found in the use case scripts.

## Patches Applied

### 1. UC-002: arXiv Parameter Fix
**File**: `examples/use_case_2_arxiv_search.py`  
**Issue**: Wrong parameter name passed to `get_and_dump_arxiv_papers()` function  
**Error**: `get_and_dump_arxiv_papers() missing 1 required positional argument: 'keywords'`  
**Fix**: Changed `'query': keywords` to `'keywords': keywords` in search_params dictionary (line 174)

**Before**:
```python
search_params = {
    'query': keywords,
    'output_filepath': args.output,
    'max_results': args.max_papers,
    'backend': args.backend
}
```

**After**:
```python
search_params = {
    'keywords': keywords,
    'output_filepath': args.output,
    'max_results': args.max_papers,
    'backend': args.backend
}
```

### 2. UC-006: Impact Factor Search Fixes
**File**: `examples/use_case_6_impact_factor.py`  
**Issues**: 
1. Default threshold too restrictive (exact match only)
2. Passing None values for min_impact/max_impact breaks search

**Fix 1**: Changed default threshold from 100 to 80 for better fuzzy matching
- Line 25: `def search_impact_factor(query: str, threshold: int = 80, ...`
- Line 74: `def process_journal_list(..., threshold: int = 80, ...`
- Line 195: `default=80, help="...default: 80"`

**Fix 2**: Modified search function to only pass non-None parameters

**Before**:
```python
results = impactor.search(
    query,
    threshold=threshold,
    min_impact=min_impact,
    max_impact=max_impact,
    sort_by=sort_by,
    return_all=return_all
)
```

**After**:
```python
# Build search parameters, only including non-None values
search_params = {
    'threshold': threshold,
    'sort_by': sort_by,
    'return_all': return_all
}

if min_impact is not None:
    search_params['min_impact'] = min_impact
if max_impact is not None:
    search_params['max_impact'] = max_impact

results = impactor.search(query, **search_params)
```

## Impact

These fixes resolved all code bugs found during execution testing:

- **UC-002**: Now successfully searches arXiv and returns results
- **UC-006**: Now successfully finds journal impact factors (220 matches for "Nature")

All fixes are backward compatible and improve the robustness of the scripts.