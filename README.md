# Billing Folder Automation

This script automates the creation of quarterly billing folders in Google Drive and populates them with copies of a billing period template.

## Prerequisites

1.  **Python 3.x** installed.
2.  A **Google Cloud Service Account** with the Drive API enabled.

## Setup

1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Credentials:**
    *   Place your Service Account key file in this directory and name it `credentials.json`.

3.  **Configuration (.env):**
    *   The script uses a `.env` file to store sensitive IDs. Ensure this file exists with the following content:
        ```ini
        TEMPLATE_FILE_ID=your_template_file_id_here
        PARENT_FOLDER_ID=your_parent_folder_id_here
        ```

## Permissions

The Service Account has its own email address (e.g., `my-service-account@my-project.iam.gserviceaccount.com`). It **cannot** access your files unless you explicitly share them.

1.  Run the script once to see the Service Account email printed in the console.
2.  **Share** your **Parent Folder** with that email (Editor access).
3.  **Share** your **Template Google Sheet** with that email (Editor access).

## Usage

Run the script:

```bash
python create_billing_folders.py
```

The script will:
1.  Authenticate using `credentials.json`.
2.  Create `Q1`, `Q2`, `Q3`, `Q4` folders in the specified Parent Folder if they don't exist.
3.  Generate 2-week billing periods starting from the configured start date.
4.  Copy the Template file into the appropriate Q-folder and rename it to the date range (e.g., `12/29/2025 - 01/11/2026`).

## Known Issues

*   **Year Transition:** If your start date is in late December (e.g., Dec 29th), the first billing period may be correctly identified as belonging to Q4 of that year. If you intend for this to be the first period of the *new* year's billing cycle, you may need to manually move this file from the `Q4` folder to the `Q1` folder.
