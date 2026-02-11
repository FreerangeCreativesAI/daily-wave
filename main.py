########## IMPORTS #################
import os
from dotenv import load_dotenv
import gspread
from google.oauth2.service_account import Credentials
import requests
import smtplib
from email.message import EmailMessage


##### SETUP GOOGLE SHEETS API ######
scopes = [
    'https://www.googleapis.com/auth/spreadsheets',
]

creds = Credentials.from_service_account_file('credentials.json', scopes=scopes)
client = gspread.authorize(creds)

######### LOAD ENV VARIABLES #######
load_dotenv()
SHEETS_API_KEY =os.getenv("SHEETS_API_KEY")
SHEET_ID = os.getenv("SHEET_ID")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
QUERY = os.getenv("SELECTED_QUERY")
GOOGLE_APP_PWD = os.getenv("GOOGLE_APP_PWD")
SENDER_EMAIL = os.getenv("SENDER_EMAIL")

######## HELPER FUNCTIONS ###########
def list_queries():
    sheet = client.open_by_key(SHEET_ID)
    worksheet_list = sheet.worksheets()  # Get a list of all worksheets in the spreadsheet 
    print("Available worksheets:")
    for worksheet in worksheet_list:
        print(worksheet.title)

def fetch_news(query):
    response = requests.get(query)
    data = response.json()
    return data

def format_news(results):
    formatted = "<html><body>"
    formatted += "<h2>Your daily wave has arrived!</h2>"
    formatted += "<p>Here are the top news stories for today:</p>"
    formatted += "<ol>"
    
    for article in results:
        formatted += "<li>"
        formatted += f"<h3>{article['title']}</h3>"
        
        if article['image_url'] != "null":
            formatted += f"<img src='{article['image_url']}' style='max-width:400px;'><br>"
        
        formatted += f"<p>{article['description']}</p>"
        formatted += f"<a href='{article['link']}'>Read more</a>"
        formatted += "</li>"
        
    formatted += "</ol></body></html>"
    return formatted
    
    
def send_email(recipient, content):
    msg = EmailMessage()
    msg['Subject'] = "Today's Daily Wave (Alcohol Categories)"
    msg['From'] = SENDER_EMAIL
    msg['To'] = recipient
    msg.add_alternative(content, subtype='html')
    
    
    
    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
       server.login(SENDER_EMAIL, GOOGLE_APP_PWD)
       server.send_message(msg)
                     
                     
    print(f"Email sent to {recipient} with content:\n{content}\n")


######## MAIN FUNCTION ##############
if __name__ == "__main__":
    # A) LOAD MAIN SHEET
    print("Opening Configuration Sheet...\n")
    sheet = client.open_by_key(SHEET_ID)
    
    # B) SELECT TAB/ QUERY
    list_queries()  # List all available worksheets to the user
    q = sheet.worksheet(QUERY)  # Select the worksheet by its title
    print(f"\nSelected query(tab): {QUERY}")
    
    # C) EXTRACT CONFIG VARIABLES FROM COLS
    query = q.col_values(2)[1]  # Get all values from the first column of the selected worksheet, excluding the header row
    query += f"&apiKey={NEWS_API_KEY}"
    
    isActive = q.col_values(1)[1]  # Get all values from the second column of the selected worksheet, excluding the header row
    isActive = {"No": False, "Yes": True}.get(isActive, False)  # Convert "Yes"/"No" to boolean, default to False if value is not recognized
    print(f"\nisActive: {isActive}")
    
    if not isActive:
        print("\nThe selected query is marked as inactive. No emails will be sent.")
        exit()  # Stop execution if the query is inactive
    
    mailRecipients = q.col_values(4)[1:]  # Get all values from the third column of the selected worksheet, excluding the header row
    print(f"\nMail recipients: {'\n'.join(mailRecipients)}")
     
    # D) Fecth news data from API
    topNews = fetch_news(query)["results"]
    
    # E) Format news data into HTML
    formattedNews = format_news(topNews)
    print(formattedNews)
    
    # F) Send email to recipients (if isActive is True)
    if isActive:
        print("\nSending email to recipients...")
        for recipient in mailRecipients:
            send_email(recipient, formattedNews)
    
    
