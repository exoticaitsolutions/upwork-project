# Upwork Job Scraper

A production-ready Python automation tool that searches for jobs on Upwork using keywords from an Excel file and exports the results to an Excel file.

## Features

- 🔍 **Automated Job Search**: Searches Upwork for jobs using keywords from Excel
- 🎯 **Smart Filtering**: Automatically applies filters (Hourly jobs, >$15/hour, sorted by newest)
- 📊 **Excel Integration**: Reads keywords from Excel and exports results to Excel
- 🌐 **Stealth Browser**: Uses Selenium with undetected-chromedriver for maximum Cloudflare bypass
- 🤖 **Human Behavior**: Realistic human-like interactions (typing, mouse movements, scrolling)
- 📝 **Structured Logging**: Comprehensive logging to both file and console
- 🔄 **Error Handling**: Robust error handling with retry logic
- 📦 **Modular Design**: Clean, extensible codebase following best practices

## Project Structure

```
upwork-job-scraper/
│
├── src/
│   ├── browser.py          # Browser management with Selenium
│   ├── scraper.py          # Upwork job scraping logic
│   ├── excel_io.py         # Excel input/output operations
│   ├── human_behavior.py   # Human-like behavior simulation
│   └── main.py             # Main entry point
│
├── config/
│   └── settings.py         # Centralized configuration
│
├── data/
│   ├── keywords.xlsx       # Input: Keywords to search (one per row)
│   └── output/
│       └── upwork_jobs.xlsx # Output: Scraped job results
│
├── logs/
│   └── upwork_scraper.log  # Application logs
│
├── browser_data/          # Browser session data (auto-created)
│
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
└── README.md              # This file
```

## Prerequisites

- Python 3.10 or higher
- pip (Python package manager)

## Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd upwork-job-scraper
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   
   # On Windows:
   venv\Scripts\activate
   
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Chrome browser:** 
   - Chrome browser must be installed on your system
   - Selenium will automatically use your installed Chrome
   - No additional browser installation needed

## Configuration

### Input File: `data/keywords.xlsx`

Create or edit `data/keywords.xlsx` with your search keywords:

- **Format**: Excel file (.xlsx)
- **Structure**: One keyword per row in the first column
- **Example**:
  | Keywords |
  |----------|
  | Python developer |
  | Data scientist |
  | Web developer |
  | Machine learning engineer |

### Search Filters

The scraper automatically applies these filters:
- **Job Type**: Hourly only
- **Minimum Rate**: > $15/hour
- **Sort By**: Newest (most recent first)
- **Results per keyword**: 20 jobs

### Browser Settings

Edit `config/settings.py` to customize:
- `BROWSER_HEADLESS`: Set to `True` to run in headless mode (default: `False`)
- `BROWSER_TIMEOUT`: Page load timeout in milliseconds (default: 30000)
- `WAIT_AFTER_LOAD`: Additional wait time after page load in seconds (default: 2)

### Proxy Configuration (Optional)

To use proxy rotation, create a `.env` file based on `.env.example`:

```bash
PROXY_LIST=proxy1.com:8080,proxy2.com:8080
PROXY_ROTATION_ENABLED=true
PROXY_AUTH_USERNAME=username  # Optional
PROXY_AUTH_PASSWORD=password  # Optional
```

## Usage

### Basic Usage

Run the scraper from the project root:

```bash
python src/main.py
```

Or from the `src` directory:

```bash
cd src
python main.py
```

### Output

Results are saved to `data/output/upwork_jobs.xlsx` with the following columns:

| Column | Description |
|--------|-------------|
| Search Keyword | The keyword used to find this job |
| Job Title | Title of the job posting |
| Job URL | Clickable URL to the job posting |
| Hourly Rate | Hourly rate or rate range |
| Posted Time | When the job was posted (recency label) |
| Job Description | Short description of the job |
| Job Type | Always "Hourly" |
| Extraction Timestamp | When this job was scraped |

### Appending Results

The scraper **appends** results to the output file by default. If a job URL already exists, it will not be duplicated. To start fresh, delete the existing `data/output/upwork_jobs.xlsx` file.

## Logging

Logs are written to:
- **File**: `logs/upwork_scraper.log`
- **Console**: Standard output

Log levels: INFO, WARNING, ERROR, DEBUG

## Error Handling

The scraper includes:
- **Retry Logic**: Automatically retries failed keyword searches (up to 3 attempts)
- **Graceful Degradation**: Continues processing even if some jobs fail to extract
- **Empty Result Handling**: Handles cases where no jobs are found
- **Network Error Handling**: Handles page load failures and timeouts

## Troubleshooting

### Cloudflare Challenge

**Interactive Mode is enabled by default** to handle Cloudflare challenges:

1. When you see the Cloudflare "Verify you are human" page:
   - The script will display clear instructions
   - Simply click the checkbox in the browser window
   - The script automatically detects when solved and continues
   - No timeout - you can take your time

2. **To disable interactive mode** (automatic-only):
   ```bash
   # Windows PowerShell
   $env:INTERACTIVE_MODE="false"
   
   # Windows CMD
   set INTERACTIVE_MODE=false
   ```

3. The browser uses persistent session data to remember solved challenges

### No jobs found

1. **Check your keywords**: Ensure keywords in `data/keywords.xlsx` are relevant
2. **Check network connection**: Ensure you can access Upwork
3. **Check filters**: The filters may be too restrictive (minimum $15/hour)
4. **Check logs**: Review `logs/upwork_scraper.log` for detailed error messages

### Browser issues

1. **Chrome not found**: Ensure Google Chrome is installed on your system
2. **Update Selenium**: Run `pip install --upgrade selenium undetected-chromedriver`
3. **Check browser settings**: Adjust timeouts in `config/settings.py`
4. **Headless mode**: Browser runs in headless mode by default. Set `BROWSER_HEADLESS=false` to see the browser

### Excel file issues

1. **File locked**: Close the Excel file if it's open
2. **Permissions**: Ensure write permissions for `data/output/` directory
3. **File format**: Ensure `openpyxl` is installed: `pip install openpyxl`

## Extending the Project

### Adding Login Support

To add Upwork login functionality:

1. Add login credentials to `config/settings.py` (use environment variables)
2. Add a `login()` method to `src/browser.py`
3. Call `login()` in `src/main.py` before scraping

### Modifying Filters

Edit the `build_search_url()` method in `src/scraper.py` to change:
- Minimum hourly rate
- Job type
- Sort order
- Results per page

### Adding More Data Fields

1. Update `_extract_job_data()` in `src/scraper.py` to extract new fields
2. Update `get_excel_columns()` in `src/excel_io.py` to include new columns

## Best Practices

- **Rate Limiting**: The scraper includes delays between keywords to avoid rate limiting
- **Respectful Scraping**: Don't run the scraper too frequently
- **Data Privacy**: Be mindful of Upwork's Terms of Service
- **Error Monitoring**: Regularly check logs for issues

## Dependencies

- **selenium**: Browser automation framework
- **undetected-chromedriver**: Enhanced Chrome driver for Cloudflare bypass
- **pandas**: Data manipulation and Excel handling
- **openpyxl**: Excel file reading/writing
- **python-dotenv**: Environment variable management (optional)

## License

This project is provided as-is for educational and personal use. Please respect Upwork's Terms of Service and robots.txt when using this tool.

## Support

For issues or questions:
1. Check the logs in `logs/upwork_scraper.log`
2. Review the troubleshooting section
3. Ensure all dependencies are installed correctly

---

**Note**: This tool is for personal use only. Always respect website terms of service and use responsibly.
