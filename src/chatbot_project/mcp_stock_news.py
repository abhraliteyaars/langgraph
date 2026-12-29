from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
import requests
import os

mcp = FastMCP("StockNews")
#alphavantage api
alphav_key = os.getenv('ALPHAVANTAGE_API_KEY')

@mcp.tool
def get_stock_price(symbol:str) ->dict:
    """ Fetch latest stock price for a given symbol(e.g:'AAPL') using Alpha Vantage using API key in URL. """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={alphav_key}"
    r = requests.get(url)
    return r.json()



if __name__ == "__main__":
    mcp.run()  # uses stdio: the client starts this file and talks to it directly