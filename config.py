"""Central configuration for repo-scout.

All editable settings — search queries, filters, scoring weights, model names,
API version, and file paths — live here so nothing is scattered across scripts.
"""

from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CACHE_DIR = BASE_DIR / "cache"
GITHUB_CACHE_DIR = CACHE_DIR / "github"
LLM_CACHE_DIR = CACHE_DIR / "llm"
TEARDOWNS_DIR = DATA_DIR / "teardowns"
RESEARCH_STATE_DIR = CACHE_DIR / "research"

RUN_DATE_PATH = DATA_DIR / "run_date.json"
RAW_REPOS_PATH = DATA_DIR / "raw_repos.json"
STAR_HISTORY_TEST_PATH = DATA_DIR / "star_history_test.json"
FILTERED_REPOS_PATH = DATA_DIR / "filtered_repos.json"
DROPPED_LOG_PATH = DATA_DIR / "dropped_log.json"
SCORED_REPOS_PATH = DATA_DIR / "scored_repos.json"
RESEARCH_NOTES_PATH = DATA_DIR / "research_notes.json"
TEARDOWNS_META_PATH = DATA_DIR / "teardowns_meta.json"
REVIEWS_PATH = DATA_DIR / "reviews.json"

# GitHub REST API settings
GITHUB_API_BASE = "https://api.github.com"
GITHUB_API_VERSION = "2026-03-10"
GITHUB_REQUEST_TIMEOUT = 30
GITHUB_MAX_RETRIES = 4
GITHUB_MIN_DELAY_SECONDS = 0.25

# Gemini model names (single place to swap models or providers)
MODEL_SCORING = "gemini-3.5-flash-lite"
MODEL_TEARDOWN = "gemini-3.6-flash"
MODEL_RESEARCH = "gemini-3.8-flash"
LLM_MAX_RETRIES = 4
LLM_TIMEOUT_SECONDS = 120

# Stage 1: Search
CREATED_WITHIN_DAYS = 365
PUSHED_WITHIN_DAYS = 30
SEARCH_STAR_RANGE = "50..5000"
PER_CATEGORY_LIMIT = 33
SEARCH_PER_QUERY = 30

# One simple phrase per query (no OR operators) so GitHub parses every filter
# predictably and every category receives an equal slice of unique repos.
SEARCH_QUERIES = {
    "agent_frameworks": [
        '"ai agent" framework in:name,description,topics',
        'topic:ai-agents framework',
    ],
    "agent_memory": [
        '"agent memory" in:name,description,topics',
        '"memory for agents" in:name,description,topics',
        'topic:ai-agents memory',
    ],
    "agent_evals": [
        '"agent eval" in:name,description,topics',
        '"agent evaluation" in:name,description,topics',
        '"llm eval" in:name,description,topics',
        'topic:ai-agents evaluation',
    ],
    "agent_observability": [
        '"agent observability" in:name,description,topics',
        '"agent tracing" in:name,description,topics',
        '"llm observability" in:name,description,topics',
        'topic:ai-agents observability',
    ],
    "agent_sandboxes": [
        '"agent sandbox" in:name,description,topics',
        '"code sandbox" in:name,description,topics',
        'topic:ai-agents sandbox',
    ],
    "agent_tool_integration": [
        '"mcp server" in:name,description,topics',
        '"agent tools" in:name,description,topics',
        '"tool calling" in:name,description,topics',
        'topic:mcp-server agent',
    ],
}

# Stage 2: Filter
EXCLUDE_REPOS = [
    "composio",
]
MAX_STARS = 5000
MAX_FILTERED_REPOS = 60

# Stage 3: Score
SCORE_BATCH_SIZE = 5
README_MAX_CHARS = 3500
SCORE_LOOKBACK_DAYS = 30
COMMITS_MAX_PAGES = 5       # up to 500 commits in last 30 days
CONTRIBUTORS_MAX_PAGES = 5  # up to 500 mapped GitHub contributors
ISSUES_MAX_PAGES = 2        # up to 200 most recent issues/PRs checked
SCORE_WEIGHTS = {
    "stars_30d": 0.30,
    "commercial_potential": 0.20,
    "outside_issues": 0.15,
    "problem_importance": 0.15,
    "commits_30d": 0.10,
    "contributors": 0.05,
    "total_stars": 0.05,
}
TEAM_AUTHOR_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}

# "check the stars" flag thresholds (shown for review, NOT deducted from score)
FLAG_UNDER_DAYS = 14
FLAG_SINGLE_DAY_SHARE = 0.50
FLAG_MIN_FORK_RATIO = 0.03
FLAG_MIN_STARS_FOR_FORK_RATIO = 100
LLM_BATCH_DELAY_SECONDS = 1.5

# Stage 4: Research
TOP_N_RESEARCH = 5
MAX_RESEARCH_LOOKUPS = 4
RESEARCH_TEXT_MAX_CHARS = 8000
RESEARCH_MAX_LINKS = 40
RESEARCH_REQUIRED_QUESTIONS = {
    "StaysUp/agentbus": (
        "Is there a public reason for the jumps in GitHub stars on 3 December 2026 "
        "(143 stars) and 16 December 2026 (486 stars)? Usual days are under 10."
    ),
}

# Stage 5: Teardowns. Words per section; a first sentence longer than this is kept
# whole, so a teardown can go slightly over 400 words.
TEARDOWN_SECTION_MAX_WORDS = 42
TEARDOWN_CASE_MAX_WORDS = 70  # "Case for" and "Case against"
