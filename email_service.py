import os
import base64
import requests
from sqlalchemy.orm import Session
from database_model import EmailLog
from datetime import datetime
from azure.identity import InteractiveBrowserCredential, TokenCachePersistenceOptions
from typing import Optional


class OutlookEmailService:
    """Service to send emails via Microsoft Graph API using delegated authentication (user login)"""
    
    def __init__(self):
        # Configure these via environment variables
        self.sender_email = os.getenv("OUTLOOK_EMAIL")
        self.tenant_id = os.getenv("AZURE_TENANT_ID")
        self.client_id = os.getenv("AZURE_CLIENT_ID")
        self.graph_url = "https://graph.microsoft.com/v1.0"
        self.credential = None
        
        # Validate required environment variables
        if not all([self.sender_email, self.tenant_id, self.client_id]):
            raise ValueError(
                "Missing required environment variables: "
                "OUTLOOK_EMAIL, AZURE_TENANT_ID, AZURE_CLIENT_ID"
            )
        
        # Initialize credential with token cache persistence
        # This allows reusing tokens across app restarts
        try:
            cache_options = TokenCachePersistenceOptions(
                allow_unencrypted_storage=False  # Encrypted token cache on Windows
            )
            self.credential = InteractiveBrowserCredential(
                tenant_id=self.tenant_id,
                client_id=self.client_id,
                token_cache=cache_options
            )
            print(f"Azure credential initialized for {self.sender_email}")
        except Exception as e:
            print(f"Failed to initialize Azure credentials: {str(e)}")
            raise
    
    def _get_access_token(self) -> str:
        """Get access token for Microsoft Graph API with user login"""
        try:
            token = self.credential.get_token("https://graph.microsoft.com/.default")
            return token.token
        except Exception as e:
            raise Exception(f"Failed to get access token: {str(e)}")
    
    def send_email_with_attachment(
        self,
        recipient_email: str,
        subject: str,
        body: str,
        attachment_path: Optional[str] = None,
        db: Optional[Session] = None
    ) -> bool:
        """
        Send email via Microsoft Graph API with user login (delegated authentication)
        
        Args:
            recipient_email: Recipient email address
            subject: Email subject
            body: Email body
            attachment_path: Path to Excel file to attach
            db: Database session for logging
            
        Returns:
            bool: True if sent successfully, False otherwise
        """
        try:
            # Get access token (may prompt user to log in on first call)
            print(f"Acquiring access token for {self.sender_email}...")
            access_token = self._get_access_token()
            
            # Build email message
            email_message = {
                "message": {
                    "subject": subject,
                    "body": {
                        "contentType": "text",
                        "content": body
                    },
                    "toRecipients": [
                        {
                            "emailAddress": {
                                "address": recipient_email
                            }
                        }
                    ]
                }
            }
            
            # Add attachment if provided
            if attachment_path and os.path.exists(attachment_path):
                with open(attachment_path, "rb") as attachment_file:
                    attachment_content = base64.b64encode(attachment_file.read()).decode("utf-8")
                    
                    # Add attachments array if it doesn't exist
                    if "attachments" not in email_message["message"]:
                        email_message["message"]["attachments"] = []
                    
                    email_message["message"]["attachments"].append({
                        "@odata.type": "#microsoft.graph.fileAttachment",
                        "name": os.path.basename(attachment_path),
                        "contentBytes": attachment_content
                    })
            
            # Send email via Graph API using /me/sendMail (works with delegated auth)
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            response = requests.post(
                f"{self.graph_url}/me/sendMail",
                json=email_message,
                headers=headers,
                timeout=30
            )
            
            # Check response status
            if response.status_code not in [200, 202]:
                raise Exception(f"Graph API error: {response.status_code} - {response.text}")
            
            # Log success
            if db:
                email_log = EmailLog(
                    recipient_email=recipient_email,
                    subject=subject,
                    status="SENT",
                    sent_at=datetime.utcnow()
                )
                db.add(email_log)
                db.commit()
            
            print(f"Email sent successfully to {recipient_email}")
            return True
            
        except Exception as e:
            # Log failure
            error_msg = str(e)
            if db:
                email_log = EmailLog(
                    recipient_email=recipient_email,
                    subject=subject,
                    status="FAILED",
                    error_message=error_msg
                )
                db.add(email_log)
                db.commit()
            
            print(f"Email send failed: {error_msg}")
            return False


# Global instance (lazy initialization)
try:
    email_service = OutlookEmailService()
except ValueError as e:
    print(f"WARNING: Email service not initialized: {str(e)}")
    print("Set environment variables and restart the application to enable email functionality")
    email_service = None
