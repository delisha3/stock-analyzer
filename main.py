import yfinance

def main():
    stock = yfinance.Ticker('BTCUSD')
    print(stock.history(period='max'))

if __name__ == "__main__":
    main()