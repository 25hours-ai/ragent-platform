from app.services.search_service import SearchService
from app.services.rag_chat_service import RAGChatService


class LLMFactory:
    @staticmethod
    def create_chat_service():
        return RAGChatService()
    
    @staticmethod
    def create_reasoner_service():
        # Implementation would go here
        pass
    
    @staticmethod
    def create_search_service():
        return SearchService()