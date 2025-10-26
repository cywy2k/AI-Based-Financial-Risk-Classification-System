import os
from sec_api import ExtractorApi, QueryApi


# prepare companies
industry_companies = {
    "Technology": ["AAPL", "MSFT", "GOOG"],
    "Finance": ["JPM", "BAC", "WFC"],
    "Healthcare": ["JNJ", "PFE", "MRK"],
    "Energy": ["XOM", "CVX", "COP"],
    "Retail": ["AMZN", "HD"],
    "Telecom": ["VZ", "TMUS"],
    "Automotive": ["TSLA", "GM"],
    "Aerospace": ["LMT", "RTX"],
    "Pharmaceutical": ["GSK", "NVS"],
    "Consumer": ["PG", "PEP"]
}
# prepare api key
queryApi = QueryApi("f8968a9a0d38fde01ee000e2a983dbe01b0836ae994a18c1ba83b98b16748fda") # replace with your own api key
extractorApi = ExtractorApi("f8968a9a0d38fde01ee000e2a983dbe01b0836ae994a18c1ba83b98b16748fda") # replace with your own api key


#get file url
def get_url(ticker, start_date = '2022-01-01', end_date = '2024-12-31'):
    query = {
      "query": f"ticker:{ticker} AND filedAt:[{start_date} TO {end_date}] AND formType:\"10-K\"",
      "from": "0",
      "size": "10",
      "sort": [{ "filedAt": { "order": "desc" } }]
    }
    return queryApi.get_filings(query)


# extract 1A part
def get_html(filings):
    result = dict()
    for filing in filings['filings']:
        filing_url = filing['linkToFilingDetails']
        filedate = filing['filedAt'][:10]
        # section_text = extractorApi.get_section(filing_url, "1A", "text")
        section_html = extractorApi.get_section(filing_url, "1A", "html")
        result[filedate] = section_html
    return result


# main function
if __name__ == "__main__":
    html_result = dict()
    for industry, tickers in industry_companies.items():
        for ticker in tickers:
            filings = get_url(ticker)
            result = get_html(filings)
            html_result[ticker] = result
            print("Finished extracting 1A section for", ticker)

    output_dir = './Processed_Data'
    os.makedirs(output_dir, exist_ok=True)

    for ticker, filing in html_result.items():
        for date, content in filing.items():
            filename = f"{date[:4]}_{ticker}_1A.txt"
            filepath = os.path.join(output_dir, filename)

            # Write the content to the file
            with open(filepath, 'w', encoding='utf-8') as file:
                file.write(content)

    print("Files have been saved successfully.")
