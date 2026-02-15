# Microsoft Graph API Email Setup Guide - User Delegated Flow

## Overview
This project uses **Microsoft Graph API with User Delegated Authentication** to send emails via Outlook. When you first send an email, the app will open a browser window prompting you to log in. Your credentials are then cached securely for future use, so you won't be prompted again (unless you clear the token cache).

**No admin consent needed!** This approach works with standard user permissions.

## Step 1: Register Your Application in Azure AD

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to **Azure Active Directory > App registrations > New registration**
3. Fill in the form:
   - **Name**: `Student Management System` (or any name)
   - **Supported account types**: `Accounts in this organizational directory only (Accenture only)`
   - **Redirect URI**: Leave blank for now (will set to public client)
   - Click **Register**

4. Copy this value to your `.env` file:
   - **Application (client) ID** → `AZURE_CLIENT_ID`
   - **Tenant ID** → `AZURE_TENANT_ID`

## Step 2: Configure OAuth Settings

1. In your registered app, go to **Authentication**
2. Under **Platform configurations**, click **Add a platform > Mobile and desktop applications**
3. Check the box for `https://login.microsoftonline.com/common/oauth2/nativeclient`
4. Click **Configure**
5. Go back to **Authentication** and enable:
   - ✅ Public client flows: **Yes**
6. Click **Save**

## Step 3: Grant Permission (No Admin Consent Needed!)

The permission is automatically granted to you as the user. When you first send an email, the browser login will ask you to grant `Mail.Send` permission - just click **Accept**.

## Step 4: Update Environment Variables

Create/update `.env` file in the project root:

```env
OUTLOOK_EMAIL=your_email@accenture.com
AZURE_TENANT_ID=your-tenant-id-here
AZURE_CLIENT_ID=your-client-id-here
DATABASE_URL=postgresql://user:password@localhost:5432/student_db
```

**That's it! No client secret needed.**

## Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 6: Test the Setup

```bash
# Start the server
uvicorn main:app --reload

# Health check
curl http://localhost:8000/

# Test email endpoint (will open browser for login on first call)
curl -X POST "http://localhost:8000/api/email-report?recipient_email=user@accenture.com&student_name=Ganesh&exam=Half"
```

**First email send:**
- The app will open a browser window
- Log in with your Accenture credentials
- Click **Accept** when prompted to grant permission
- Email will send
- Token is cached for future use

**Subsequent email sends:**
- No browser prompt (cached token is reused)
- Emails send directly

## Token Cache & Privacy

- Tokens are stored in Windows Credential Manager (encrypted)
- Only accessible by your user account
- Cleared automatically when you log out or change passwords
- Can manually clear by running: `az account clear` (if Azure CLI installed)

## Troubleshooting

### "No browser window opens"
- The default browser may not be detectable
- Manually copy the link from the console output and paste it in your browser
- Complete the login flow and paste the code back to the console

### "Browser stuck on loading"
- The redirect URI may not be configured correctly
- Verify in Azure Portal: **Authentication > Public client flows** is set to **Yes**

### Token expired or cached token invalid
- Delete the cached token and retry (app will prompt for login again)
- Cache location: `~/.cache/msal_account_cache.bin` on Linux/Mac, or Windows Credential Manager

### "Permission denied for Mail.Send"
- Ensure you have a mailbox configured in your Accenture account
- Exchange mailbox permissions may need to be enabled by your IT admin

## Key Differences from App-Only Flow

| Feature | User Delegated | App-Only |
|---------|---|---|
| **Admin Consent** | ❌ Not needed | ✅ Required |
| **User Interaction** | Browser login (cached) | Fully automated |
| **Client Secret** | ❌ Not needed | ✅ Required |
| **Permissions** | User's own permissions | Org-wide |
| **Setup Complexity** | 🟢 Simpler | 🔴 More complex |

## Architecture

The application now uses:
- **Azure AD** for authentication (OAuth2 Delegated Authentication flow)
- **Interactive Browser Credential** for user login (automatic browser window)
- **Token caching** for seamless subsequent calls
- **Microsoft Graph API** for sending emails
- **PostgreSQL** for storing email logs

## Additional Resources

- [Microsoft Graph API Documentation](https://docs.microsoft.com/en-us/graph/api/user-sendmail)
- [Azure AD App Registration Guide](https://docs.microsoft.com/en-us/azure/active-directory/develop/quickstart-register-app)
- [Azure Identity Python SDK - InteractiveBrowserCredential](https://github.com/Azure/azure-sdk-for-python/tree/main/sdk/identity)
- [Token Caching in MSAL](https://docs.microsoft.com/en-us/python/api/overview/azure/identity-readme?view=azure-python#token-caching)

