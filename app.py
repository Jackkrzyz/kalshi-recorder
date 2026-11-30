import requests

BASE_URL = "https://external-api.kalshi.com/trade-api/v2"


url = BASE_URL + "/markets"

market = input("Enter Kalshi Market: ")


orderbook = requests.get(url + "/" + market + "/orderbook")



orderbook.raise_for_status()

OBdata = orderbook.json()


print(OBdata)
    
