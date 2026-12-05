import json
import time
from datetime import datetime, timedelta
from pykrx import stock

# 최근 영업일 자동 찾기 (주말/공휴일 멈춤 방지)
def get_last_business_day():
    for i in range(10):
        day = (datetime.now() - timedelta(days=i)).strftime("%Y%m%d")
        df = stock.get_market_ohlcv(day, market="KOSPI")
        if not df.empty and df['거래대금'].sum() > 0:
            return day
    return datetime.now().strftime("%Y%m%d")

end_date = get_last_business_day()
start_date = (datetime.strptime(end_date, "%Y%m%d") - timedelta(days=365)).strftime("%Y%m%d")

def analyze_stock_pattern(ticker, name):
    try:
        df_price = stock.get_market_ohlcv(start_date, end_date, ticker)
        if len(df_price) < 60:
            return None

        df_inv = stock.get_market_trading_value_by_date(start_date, end_date, ticker)
        df = df_price.join(df_inv[['외국인합계', '기관합계']], how='inner')

        df['MA5'] = df['종가'].rolling(window=5).mean()
        df['MA20'] = df['종가'].rolling(window=20).mean()
        df['Next_High_Pct'] = (df['고가'].shift(-1) - df['종가']) / df['종가'] * 100

        cond_pullback = (
            (df['종가'] > df['MA20']) &
            (df['저가'] <= df['MA5'] * 1.01) &
            (df['종가'] >= df['MA5'] * 0.99) &
            ((df['외국인합계'] > 0) | (df['기관합계'] > 0))
        )

        matched = df[cond_pullback].dropna(subset=['Next_High_Pct'])
        total_cnt = len(matched)

        if total_cnt < 3:
            return None

        win_cnt = len(matched[matched['Next_High_Pct'] >= 1.5])
        win_rate = round((win_cnt / total_cnt) * 100, 1)
        avg_return = round(matched['Next_High_Pct'].mean(), 2)

        return {
            "name": name,
            "pattern": "5일선눌림+수급",
            "count": total_cnt,
            "winRate": win_rate,
            "avgReturn": avg_return
        }
    except Exception:
        return None

def main():
    print(f"기준 영업일: {end_date}")
    df_today = stock.get_market_ohlcv(end_date, market="ALL")
    # 거래대금 상위 150개 주요 종목 대상 (속도 최적화)
    top_tickers = df_today.sort_values(by="거래대금", ascending=False).head(150).index.tolist()

    winrate_db = {}
    for ticker in top_tickers:
        name = stock.get_market_ticker_name(ticker)
        res = analyze_stock_pattern(ticker, name)
        if res:
            winrate_db[ticker] = res
        time.sleep(0.1)

    with open("winrate_db.json", "w", encoding="utf-8") as f:
        json.dump(winrate_db, f, ensure_ascii=False, indent=2)

    print(f"저장 완료: 총 {len(winrate_db)}개 종목")

if __name__ == "__main__":
    main()
