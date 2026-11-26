"""外部资源来源适配器。"""

from qed_tracker.providers.arxiv import ArxivProvider
from qed_tracker.providers.books import create_book_providers
from qed_tracker.providers.paper_advisor import LlmPaperAdvisor

__all__ = ["ArxivProvider", "LlmPaperAdvisor", "create_book_providers"]
