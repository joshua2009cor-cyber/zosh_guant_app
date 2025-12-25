import streamlit as st
import pandas as pd
import FinanceDataReader as fdr
import yfinance as yf
import pandas_ta as ta
import requests
from bs4 import BeautifulSoup
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timedelta

# ---------------------------------------------------------
# 1. 페이지 기본 설정 & 스타일
# ---------------------------------------------------------
st.set_page_config(
    page_title="조쉬의 퀀트 플랫폼 (4-in-1)",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 한글 폰트 설정 (Streamlit Cloud 호환용 sans-serif)
plt.rcParams['font.family'] = 'sans-serif' 
plt.rcParams['axes.unicode_minus'] = False

# ---------------------------------------------------------
# 2. 공통 유틸리티 함수
# ---------------------------------------------------------
@st.cache_data(ttl=3600)
def get_stock_name_naver(code):
    """네이버 금융에서 한글 종목명 크롤링"""
    try:
        url = f"https://finance.naver.com/item/main.naver?code={code}"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.text, 'html.parser')
        name = soup.select_one('.wrap_company h2 a').text
        return name
    except:
        return code

@st.cache_data(ttl=600)
def get_data_yf(ticker, period="2y"):
    """Yfinance 데이터 다운로드 (캐싱 적용)"""
    try:
        df = yf.download(ticker, period=period, progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df
    except:
        return pd.DataFrame()

# ---------------------------------------------------------
# 3. [기능 1] 🛡️ MDD 가이드 (레버리지 장기투자)
# ---------------------------------------------------------
def page_mdd_guide():
    st.header("🛡️ MDD 가이드 (레버리지 장기투자)")
    st.caption("나스닥 100 지수의 MDD를 기반으로 TQQQ/QLD 매수 비중을 조절하는 전략")
    
    with st.expander("📖 3단계 매수 전략 확인하기"):
        st.markdown("""
        **[매월 1일 행동 강령]**
        * **🎉 신고가 (MDD 0~1%)**: 즐기세요! (현금 부족 시 부분 익절 리밸런싱)
        * **🟢 1단계 (MDD 1~15%)**: 평온합니다. **1배(기본)** 적립.
        * **🟡 2단계 (MDD 15~30%)**: 기회입니다. **2배** 매수.
        * **🔴 3단계 (MDD 30% 이상)**: 공포에 사세요. **4배** 공격 매수.
        """)

    col1, col2, col3 = st.columns(3)
    
    with col1:
        target_input = st.text_input("매수할 종목", value="418660", help="예: 418660(한국), TQQQ(미국)")
    with col2:
        bench_options = {
            "^NDX": "🇺🇸 나스닥 100 (오리지널)",
            "^IXIC": "🇺🇸 나스닥 종합",
            "QQQ": "QQQ (1배)",
            "QLD": "QLD (2배)",
            "TQQQ": "TQQQ (3배)",
            "^GSPC": "🇺🇸 S&P 500"
        }
        bench_key = st.selectbox("MDD 기준 지수", list(bench_options.keys()), format_func=lambda x: bench_options[x])
    with col3:
        budget_str = st.text_input("월 기본 예산", value="1,000,000")

    if st.button("🚀 MDD 전략 분석 시작", type="primary"):
        with st.spinner("지수 및 종목 데이터 분석 중..."):
            try:
                budget = float(budget_str.replace(',', ''))
                raw_target = target_input.strip().upper()
                is_korean = False
                target_name = raw_target
                target_ticker = raw_target

                # 1. 타겟 종목 분석
                if raw_target.isdigit(): # 한국 주식
                    is_korean = True
                    target_name = get_stock_name_naver(raw_target)
                    target_ticker = f"{raw_target}.KS"
                    df = get_data_yf(target_ticker)
                    if df.empty:
                        target_ticker = f"{raw_target}.KQ"
                        df = get_data_yf(target_ticker)
                else: # 미국 주식
                    df = get_data_yf(target_ticker)

                if df.empty:
                    st.error(f"❌ '{raw_target}' 데이터를 찾을 수 없습니다.")
                    return
                
                current_price = float(df['Close'].iloc[-1])

                # 2. 벤치마크(지수) 분석
                df_sig = get_data_yf(bench_key, period="5y")
                
                if df_sig.empty:
                    st.error(f"❌ 지수 '{bench_key}' 데이터를 가져올 수 없습니다.")
                    return

                sig_price = float(df_sig['Close'].iloc[-1])
                sig_high = float(df_sig['High'].max())
                mdd = (sig_price - sig_high) / sig_high * 100
                mdd_abs = abs(mdd)

                # 3. 전략 판정
                if mdd_abs < 1.0:
                    phase = "🎉 [0단계] 신고가 (High)"
                    mult = 1.0
                    msg = "축하합니다! 상승장을 즐기세요. (필요시 부분 익절)"
                    color = "blue"
                    bg_color = "#e6f3ff"
                elif mdd_abs < 15:
                    phase = "🟢 [1단계] 평온 (Normal)"
                    mult = 1.0
                    msg = "시장이 안정적입니다. 정해진 기본 금액만 적립하세요."
                    color = "green"
                    bg_color = "#e6f9ec"
                elif 15 <= mdd_abs < 30:
                    phase = "🟡 [2단계] 기회 (Chance)"
                    mult = 2.0
                    msg = "하락폭 확대! 평단가를 낮출 2배 매수 기회입니다."
                    color = "orange"
                    bg_color = "#fff8e6"
                else:
                    phase = "🔴 [3단계] 공포 (Panic)"
                    mult = 4.0
                    msg = "진짜 바겐세일입니다! 4배 공격 매수하세요."
                    color = "red"
                    bg_color = "#ffe6e6"

                buy_amount = budget * mult
                buy_shares = buy_amount / current_price
                currency = "₩" if is_korean else "$"
                
                # 결과 출력
                st.markdown(f"""
                <div style="background-color: {bg_color}; padding: 20px; border-radius: 10px; border: 2px solid {color};">
                    <h3 style="margin:0; color:#333;">{target_name}</h3>
                    <p style="color:gray;">현재가: {currency}{current_price:,.0f} | 기준: {bench_options[bench_key]}</p>
                    <hr style="margin: 10px 0;">
                    <h2 style="color:{color}; margin:0;">{phase}</h2>
                    <p style="font-weight:bold; font-size:1.1em; margin-top:5px;">기준 지수 MDD: {mdd:.2f}%</p>
                    <p style="margin-top:10px;">💡 {msg}</p>
                </div>
                """, unsafe_allow_html=True)
                
                st.write("")
                col_res1, col_res2 = st.columns(2)
                with col_res1:
                    st.metric("📅 오늘 추천 매수액", f"{currency}{buy_amount:,.0f}", f"기본 예산의 {mult}배")
                with col_res2:
                    st.metric("예상 매수 수량", f"{buy_shares:.2f}주")

                # 차트
                with st.expander("📊 최근 1년 차트 보기", expanded=True):
                    df_recent = df.tail(250)
                    fig, ax = plt.subplots(figsize=(10, 4))
                    ax.plot(df_recent.index, df_recent['Close'], color=color, label='Price')
                    ax.set_title(f"{target_name} 주가 추이", fontsize=12)
                    ax.grid(True, linestyle='--', alpha=0.5)
                    ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
                    st.pyplot(fig)

            except Exception as e:
                st.error(f"오류 발생: {e}")

# ---------------------------------------------------------
# 4. [기능 2] 🦵 무릎 판단기 (단기 스윙)
# ---------------------------------------------------------
def page_knee_judge():
    st.header("🦵 무릎 판단기 (단기/스윙 발굴)")
    st.info("조건: 거래대금 300억↑ + 바닥 대비 10%↑ + 20일선 안착 + 윗꼬리 짧음")

    if st.button("🚀 전 종목 스캔 시작 (시간이 좀 걸려요)", type="primary"):
        status_area = st.empty()
        status_area.info("KOSPI/KOSDAQ 전 종목 데이터를 가져오는 중입니다...")
        
        try:
            df_krx = fdr.StockListing('KRX')
            
            # 1차 필터: 거래대금 300억 이상 (빠른 연산)
            cond_money = df_krx['Amount'] >= 30000000000 
            df_krx['Close'] = pd.to_numeric(df_krx['Close'], errors='coerce')
            df_krx['Open'] = pd.to_numeric(df_krx['Open'], errors='coerce')
            cond_red = df_krx['Close'] >= df_krx['Open'] # 양봉
            
            candidates = df_krx[cond_money & cond_red].copy()
            
            if candidates.empty:
                status_area.error("거래대금 300억 이상인 양봉 종목이 없습니다.")
                return

            status_area.info(f"1차 통과: {len(candidates)}개 종목. 정밀 차트 분석 중...")
            
            results = []
            progress_bar = st.progress(0)
            total = len(candidates)
            
            for idx, (i, row) in enumerate(candidates.iterrows()):
                try:
                    code = str(row['Code'])
                    name = row['Name']
                    
                    df = fdr.DataReader(code, (datetime.now() - timedelta(days=365)))
                    if len(df) < 25: continue

                    curr = df.iloc[-1]
                    prev = df.iloc[-2] if len(df) > 1 else curr
                    
                    close = curr['Close']
                    high = curr['High']
                    open_p = curr['Open']
                    ma5 = df['Close'].rolling(5).mean().iloc[-1]
                    ma20 = df['Close'].rolling(20).mean().iloc[-1]
                    
                    if close < ma20: continue # 20일선 아래 탈락
                    
                    disparity = (close / ma20) * 100
                    if disparity > 110: continue # 이격도 너무 크면 탈락
                    
                    upper_shadow = high - close
                    body = close - open_p
                    if body > 0 and (upper_shadow > body): continue # 윗꼬리 길면 탈락
                    
                    is_golden = ma5 >= ma20
                    vol_ratio = (curr['Volume'] / prev['Volume'] * 100) if prev['Volume'] > 0 else 0
                    
                    year_min = df['Close'].tail(240).min()
                    rebound = ((close - year_min) / year_min) * 100
                    if not (10 <= rebound <= 50): continue # 바닥 대비 10~50% 상승만

                    results.append({
                        "종목명": name,
                        "현재가": f"{close:,}원",
                        "등락률": f"{row['ChagesRatio']:.2f}%",
                        "거래대금": f"{int(row['Amount']/100000000):,}억",
                        "바닥상승": f"{rebound:.1f}%",
                        "거래량비율": f"{vol_ratio:.0f}%",
                        "비고": "골든크로스" if is_golden else "-"
                    })
                except: continue
                
                progress_bar.progress((idx + 1) / total)

            status_area.empty()
            progress_bar.empty()

            if results:
                st.success(f"검색 완료! {len(results)}개 종목 발견")
                st.dataframe(pd.DataFrame(results), use_container_width=True)
            else:
                st.warning("조건에 맞는 종목이 없습니다.")

        except Exception as e:
            st.error(f"오류 발생: {e}")

# ---------------------------------------------------------
# 5. [기능 3] 🛒 스마트 무한매수 (비중 조절)
# ---------------------------------------------------------
def page_smart_buying():
    st.header("🛒 스마트 무한매수 (RSI 비중 조절)")
    st.caption("추세와 RSI를 분석해 오늘 매수할 금액(0.5~2배)을 알려줍니다.")

    col1, col2, col3 = st.columns(3)
    with col1:
        ticker = st.text_input("종목코드", value="453950")
    with col2:
        bench_sel = st.selectbox("비교 시장", ["자동 감지", "🇺🇸 나스닥 100", "🇰🇷 코스피", "🇰🇷 코스닥"])
    with col3:
        budget_str = st.text_input("1회 매수 기준액", value="400,000")

    if st.button("💰 매수 비중 분석", type="primary"):
        with st.spinner("분석 중..."):
            try:
                base_amount = float(budget_str.replace(',', ''))
                raw_ticker = ticker.strip().upper()
                is_korean = False
                search_ticker = raw_ticker

                if raw_ticker.isdigit():
                    is_korean = True
                    search_ticker = f"{raw_ticker}.KS"
                
                df = get_data_yf(search_ticker)
                if df.empty and is_korean:
                    search_ticker = f"{raw_ticker}.KQ"
                    df = get_data_yf(search_ticker)
                
                if df.empty:
                    st.error("데이터 없음")
                    return
                
                df['RSI'] = df.ta.rsi(length=14)
                df['MA200'] = df.ta.sma(length=200)
                
                curr = df.iloc[-1]
                price = curr['Close']
                rsi = curr['RSI']
                ma200 = curr['MA200'] if pd.notna(curr['MA200']) else price

                is_bull = price >= ma200
                disparity = (price / ma200) * 100
                
                mult = 0; action = ""; color = "gray"
                
                if disparity >= 130:
                    mult = 0; action = "🚨 이격 과열 (매수 금지)"; color = "purple"
                elif is_bull:
                    if rsi <= 40: mult=2; action="🔥 강력 매수 (2배)"; color="red"
                    elif rsi <= 55: mult=1; action="✅ 일반 매수 (1배)"; color="green"
                    elif rsi <= 65: mult=0.5; action="🛡️ 절반 매수 (0.5배)"; color="orange"
                    else: mult=0; action="⏳ 관망 (RSI 높음)"; color="gray"
                else: 
                    if rsi >= 60: mult=0; action="⛔ 하락장 과열 (매수 금지)"; color="blue"
                    else: mult=0.5; action="🛡️ 하락장 줍줍 (0.5배)"; color="blue"

                buy_amt = base_amount * mult
                currency = "원" if is_korean else "$"

                st.success("분석 완료!")
                st.metric("오늘의 추천 매수액", f"{currency}{buy_amt:,.0f}", f"{action}")
                
                st.info(f"현재가: {currency}{price:,.0f} | RSI: {rsi:.1f} | 추세: {'상승장' if is_bull else '하락장'}")

            except Exception as e:
                st.error(f"오류: {e}")

# ---------------------------------------------------------
# 6. [기능 4] 🤷‍♂️ 어깨 판독기 (매도 진단)
# ---------------------------------------------------------
def page_shoulder_reader():
    st.header("🤷‍♂️ 어깨 판독기 (포트폴리오 진단)")
    st.caption("엑셀 파일을 업로드하면 내 종목들의 매도/홀딩 여부를 진단합니다.")
    
    with st.expander("엑셀 파일 양식 확인"):
        st.write("컬럼명: 종목코드, 종목명, 수량, 매수가")

    uploaded_file = st.file_uploader("포트폴리오 업로드 (xlsx, csv)", type=['xlsx', 'csv'])
    cash_input = st.number_input("보유 현금", value=0, step=10000)

    if uploaded_file and st.button("📂 진단 시작", type="primary"):
        with st.spinner("자산 진단 중..."):
            try:
                if uploaded_file.name.endswith('.csv'): df = pd.read_csv(uploaded_file)
                else: df = pd.read_excel(uploaded_file)
                
                df.columns = [c.strip() for c in df.columns]
                res_data = []
                
                for idx, row in df.iterrows():
                    code = str(row['종목코드']).strip()
                    qty = row['수량']
                    avg_price = row['매수가']
                    
                    clean_code = code.split('.')[0]
                    is_korean = clean_code.isdigit()
                    if is_korean: clean_code = clean_code.zfill(6)
                    
                    stock_df = fdr.DataReader(clean_code)
                    if stock_df.empty: continue
                    
                    curr_price = float(stock_df['Close'].iloc[-1])
                    eval_amt = curr_price * qty
                    ret = (curr_price - avg_price) / avg_price * 100
                    
                    # 진단 로직 (간소화)
                    ma20 = stock_df['Close'].tail(20).mean()
                    ma5 = stock_df['Close'].tail(5).mean()
                    
                    diag = "HOLD (양호)"
                    if ret > 20 and ma5 < ma20: diag = "익절 고민 (데드크로스)"
                    elif ret < -10: diag = "소외주 (주의)"
                    
                    res_data.append({
                        "종목명": row.get('종목명', code),
                        "수익률": f"{ret:.2f}%",
                        "평가금액": eval_amt,
                        "진단": diag
                    })
                
                total_stock = sum(p['평가금액'] for p in res_data)
                total_asset = total_stock + cash_input
                
                final_df = []
                for p in res_data:
                    p['비중'] = f"{(p['평가금액']/total_asset)*100:.1f}%"
                    p['평가금액'] = f"{int(p['평가금액']):,}원"
                    final_df.append(p)
                
                final_df.insert(0, {"종목명": "💰 현금", "비중": f"{(cash_input/total_asset)*100:.1f}%", "수익률": "-", "평가금액": f"{int(cash_input):,}원", "진단": "총알"})
                
                st.success(f"총 자산: {int(total_asset):,}원")
                st.dataframe(pd.DataFrame(final_df), use_container_width=True)

            except Exception as e:
                st.error(f"분석 실패: {e}")

# ---------------------------------------------------------
# 7. 메인 라우팅
# ---------------------------------------------------------
def main():
    with st.sidebar:
        st.title("💎 조쉬의 퀀트 도구함")
        st.markdown("---")
        menu = st.radio("메뉴 선택", 
                 ["🏠 홈 (Home)", "🛡️ MDD 가이드 (장기)", "🦵 무릎 판단기 (스윙)", "🛒 스마트 무한매수 (비중)", "🤷‍♂️ 어깨 판독기 (매도)"])
        st.markdown("---")
        st.caption("ver 4.0 (All-in-One)")

    if menu == "🏠 홈 (Home)":
        st.title("👋 환영합니다, 조쉬님!")
        st.markdown("""
        ### 조쉬의 4-in-1 퀀트 플랫폼
        
        원하는 투자 스타일에 맞는 도구를 선택하세요.
        
        1. **🛡️ MDD 가이드 (장기투자)**
           - 레버리지 ETF(TQQQ, QLD)를 MDD 기반으로 안전하게 적립
        2. **🦵 무릎 판단기 (단기/스윙)**
           - '무릎'에서 사서 '어깨'에 팔기 위한 저점 발굴기
        3. **🛒 스마트 무한매수 (비중 조절)**
           - RSI와 이격도를 보고 오늘 살 금액을 결정
        4. **🤷‍♂️ 어깨 판독기 (매도 타이밍)**
           - 내 계좌 종목들의 매도/홀딩 여부 진단
        """)
    elif menu == "🛡️ MDD 가이드 (장기)":
        page_mdd_guide()
    elif menu == "🦵 무릎 판단기 (스윙)":
        page_knee_judge()
    elif menu == "🛒 스마트 무한매수 (비중)":
        page_smart_buying()
    elif menu == "🤷‍♂️ 어깨 판독기 (매도)":
        page_shoulder_reader()

if __name__ == "__main__":
    main()