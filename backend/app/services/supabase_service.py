from supabase import create_client, Client
from app.config import settings

class SupabaseService:
    def __init__(self):
        # We only initialize if keys are provided.
        # This keeps the health endpoints working even without credentials.
        self.client: Client | None = None
        
        if settings.supabase_url and settings.supabase_secret_key:
            self.client = create_client(
                settings.supabase_url, 
                settings.supabase_secret_key
            )
            
    def is_connected(self) -> bool:
        return self.client is not None

    def save_analysis_record(self, record: dict):
        """
        Future implementation: save analysis results to DB
        """
        if not self.is_connected():
            return None
        # return self.client.table("analysis_history").insert(record).execute()
        pass

# Singleton instance
supabase_service = SupabaseService()
