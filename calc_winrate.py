import json
import time
from datetime import datetime, timedelta
from pykrx import stock

# 분석 기간 설정 (최근 2년)
end_date = datetime.now().strftime("%Y%m%d")
start_date = (datetime.now() - timedelta(days=730)).strftime("%Y%m%d")

def analyze_stock_pattern(ticker, name):
    try:
        df_price = stock.get_market_ohlcv(start_date, end_date, ticker)
        if len(df_price) < 60:
            return None

        # 외국인·기관 순매수 데이터 결합
        df_inv = stock.get_market_trading_value_by_date(start_date, end_date, ticker)
        df = df_price.join(df_inv[['외국인합계', '기관합계']], how='inner')

        df['MA5'] = df['종가'].rolling(window=5).mean()
        df['MA20'] = df['종가'].rolling(window=20).mean()
        df['Next_High_Pct'] = (df['고가'].shift(-1) - df['종가']) / df['종가'] * 100

        # 예시 조건: 20일선 위 정배열 + 5일선 눌림목 + 외인/기관 순매수
        cond_pullback = (
            (df['종가'] > df['MA20']) &
            (df['저가'] <= df['MA5'] * 1.01) &
            (df['종가'] >= df['MA5'] * 0.99) &
            ((df['외국인합계'] > 0) | (df['기관합계'] > 0))
        )

        matched = df[cond_pullback].dropna(subset=['Next_High_Pct'])
        total_cnt = len(matched)

        if total_cnt < 5:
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
    df_today = stock.get_market_ohlcv(end_date, market="ALL")
    top_tickers = df_today.sort_values(by="거래대금", ascending=False).head(300).index.tolist()

    winrate_db = {}
    for ticker in top_tickers:
        name = stock.get_market_ticker_name(ticker)
        res = analyze_stock_pattern(ticker, name)
        if res:
            winrate_db[ticker] = res
        time.sleep(0.2)

    # 결과를 JSON 파일로 저장
    with open("winrate_db.json", "w", encoding="utf-8") as f:
        json.dump(winrate_db, f, ensure_ascii=False, indent=2)

    print(f"저장 완료: 총 {len(winrate_db)}개 종목")

if __name__ == "__main__":
    main()
