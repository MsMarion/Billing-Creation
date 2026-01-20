import os
import datetime
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.service_account import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Load environment variables from .env file
load_dotenv()

# --- CONFIGURATION ---
# Path to your service account key file or client secret file
CREDENTIALS_FILE = 'credentials.json' 

# ID of the template file to copy (Loaded from .env)
TEMPLATE_FILE_ID = os.getenv('TEMPLATE_FILE_ID')

# ID of the parent folder where Q# folders will be created. (Loaded from .env)
PARENT_FOLDER_ID = os.getenv('PARENT_FOLDER_ID')

# Start date for the billing periods (Year, Month, Day)
START_DATE = datetime.date(2025, 12, 29)

# The target year we are generating for (loop condition)
TARGET_YEAR = 2026

# Number of weeks per billing period
WEEKS_PER_PERIOD = 2

# Scopes required for the script
SCOPES = ['https://www.googleapis.com/auth/drive']

def authenticate():
    """Authenticates and returns the Drive service."""
    creds = None
    
    # 1. Try Service Account first
    if os.path.exists(CREDENTIALS_FILE):
        try:
            creds = Credentials.from_service_account_file(
                CREDENTIALS_FILE, scopes=SCOPES)
            # Service Account credentials don't need manual validation check here; 
            # the library handles token fetching on first request.
            return build('drive', 'v3', credentials=creds)
        except ValueError:
            # If that fails, it might be a client_secret.json for OAuth user flow
            pass

    # 2. Fallback to User OAuth (if Service Account failed or file didn't exist)
    if os.path.exists('token.json'):
            from google.oauth2.credentials import Credentials as UserCredentials
            creds = UserCredentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if os.path.exists(CREDENTIALS_FILE):
                    flow = InstalledAppFlow.from_client_secrets_file(
                        CREDENTIALS_FILE, SCOPES)
                    creds = flow.run_local_server(port=0)
                    # Save the credentials for the next run
                    with open('token.json', 'w') as token:
                        token.write(creds.to_json())
            else:
                raise FileNotFoundError(f"Could not find credentials file: {CREDENTIALS_FILE}")

    return build('drive', 'v3', credentials=creds)

def find_file_by_name(service, name, mime_type=None, parent_id=None):
    """Finds a file or folder by name."""
    query = f"name = '{name}' and trashed = false"
    if mime_type:
        query += f" and mimeType = '{mime_type}'"
    if parent_id:
        query += f" and '{parent_id}' in parents"
    
    results = service.files().list(q=query, fields="files(id, name)").execute()
    files = results.get('files', [])
    
    if not files:
        return None
    return files[0] # Return the first match

def create_folder(service, name, parent_id=None):
    """Creates a folder."""
    file_metadata = {
        'name': name,
        'mimeType': 'application/vnd.google-apps.folder'
    }
    if parent_id:
        file_metadata['parents'] = [parent_id]
    
    file = service.files().create(body=file_metadata, fields='id').execute()
    
    print(f"Created folder: {name} (ID: {file.get('id')})")
    return file.get('id')

def copy_file(service, file_id, new_name, parent_id):
    """Copies a file to a new location with a new name."""
    file_metadata = {
        'name': new_name,
        'parents': [parent_id]
    }
    file = service.files().copy(
        fileId=file_id, body=file_metadata, fields='id').execute()
    print(f"Created file: {new_name}")
    return file.get('id')

def get_quarter(date_obj):
    """Returns the quarter (Q1-Q4) for a given date."""
    return (date_obj.month - 1) // 3 + 1

def main():
    try:
        service = authenticate()
        
        # Get the service account email to display to the user
        about = service.about().get(fields="user").execute()
        sa_email = about['user']['emailAddress']
        print(f"Authenticated as: {sa_email}")
        print("IMPORTANT: Ensure you have shared the Template File and Parent Folder with this email address!\n")
        
        print(f"Using Template ID: {TEMPLATE_FILE_ID}")
        print(f"Target Parent Folder ID: {PARENT_FOLDER_ID}")
        print(f"Start Date: {START_DATE}")

        # 2. Prepare for loop
        current_date = START_DATE
        
        # Cache for created/found quarter folders to avoid repeated API calls
        quarter_folders = {} 

        # Loop while the current date is within the target year (or the very end of previous year)
        # We allow the loop to run if the year is <= TARGET_YEAR. 
        # Note: If START_DATE is Dec 29, 2025, it will run.
        while current_date.year <= TARGET_YEAR:
            # Calculate end of the period
            end_date = current_date + datetime.timedelta(days=13) # 14 days total inclusive
            
            # Format the date range string
            date_range_str = f"{current_date.strftime('%m/%d/%Y')} - {end_date.strftime('%m/%d/%Y')}"
            
            # Determine Quarter based on the START date of the period
            # (Or should it be based on end date? Usually start date is fine)
            q_num = get_quarter(current_date)
            q_name = f"Q{q_num}"
            
            # 3. Ensure Quarter Folder Exists
            if q_num not in quarter_folders:
                # Check if it exists in Drive
                existing_q = find_file_by_name(service, q_name, mime_type='application/vnd.google-apps.folder', parent_id=PARENT_FOLDER_ID)
                if existing_q:
                    quarter_folders[q_num] = existing_q['id']
                    print(f"Found existing folder: {q_name}")
                else:
                    # Create it
                    quarter_folders[q_num] = create_folder(service, q_name, parent_id=PARENT_FOLDER_ID)
            
            parent_q_id = quarter_folders[q_num]

            # 4. Copy Template
            # Check if file already exists to avoid duplicates
            existing_file = find_file_by_name(service, date_range_str, parent_id=parent_q_id)
            if not existing_file:
                copy_file(service, TEMPLATE_FILE_ID, date_range_str, parent_q_id)
            else:
                print(f"Skipping {date_range_str}, already exists.")

            # Move to next period
            current_date += datetime.timedelta(weeks=WEEKS_PER_PERIOD)

        print("Done!")

    except HttpError as error:
        print(f"An error occurred: {error}")
    except Exception as e:
        print(f"A general error occurred: {e}")

if __name__ == '__main__':
    main()
