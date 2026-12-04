import json
import re
import urllib.request

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="글로벌 주식 추세 분석", page_icon="📈", layout="wide")

# ──────────────────────────────────────────────
# 종목 사전 (이름 → 야후파이낸스 티커)
# 목록에 없는 종목은 티커/종목코드로도 검색할 수 있습니다.
#   한국: 293490.KQ  /  미국: AAPL  /  일본: 7203.T  /  홍콩: 0700.HK
#   중국: 600519.SS, 000858.SZ  /  대만: 2330.TW  /  영국: SHEL.L  /  독일: SAP.DE
# ──────────────────────────────────────────────
STOCKS = {
    "삼성전자": "005930.KS",
    "삼성전자우": "005935.KS",
    "SK하이닉스": "000660.KS",
    "LG에너지솔루션": "373220.KS",
    "삼성바이오로직스": "207940.KS",
    "현대차": "005380.KS",
    "기아": "000270.KS",
    "셀트리온": "068270.KS",
    "KB금융": "105560.KS",
    "신한지주": "055550.KS",
    "하나금융지주": "086790.KS",
    "우리금융지주": "316140.KS",
    "POSCO홀딩스": "005490.KS",
    "포스코홀딩스": "005490.KS",
    "NAVER": "035420.KS",
    "네이버": "035420.KS",
    "카카오": "035720.KS",
    "카카오뱅크": "323410.KS",
    "LG화학": "051910.KS",
    "삼성SDI": "006400.KS",
    "현대모비스": "012330.KS",
    "삼성물산": "028260.KS",
    "한화에어로스페이스": "012450.KS",
    "HD현대중공업": "329180.KS",
    "두산에너빌리티": "034020.KS",
    "크래프톤": "259960.KS",
    "삼성생명": "032830.KS",
    "삼성화재": "000810.KS",
    "한국전력": "015760.KS",
    "SK이노베이션": "096770.KS",
    "SK텔레콤": "017670.KS",
    "KT": "030200.KS",
    "LG전자": "066570.KS",
    "삼성전기": "009150.KS",
    "하이브": "352820.KS",
    "엔씨소프트": "036570.KS",
    "포스코퓨처엠": "003670.KS",
    "현대건설": "000720.KS",
    "대한항공": "003490.KS",
    "한미반도체": "042700.KS",
    "두산로보틱스": "454910.KS",
    "LG": "003550.KS",
    "SK": "034730.KS",
    "롯데케미칼": "011170.KS",
    "고려아연": "010130.KS",
    "현대글로비스": "086280.KS",
    "이마트": "139480.KS",
    "아모레퍼시픽": "090430.KS",
    "한화오션": "042660.KS",
    "에이피알": "278470.KS",
    # 코스닥
    "에코프로비엠": "247540.KQ",
    "에코프로": "086520.KQ",
    "알테오젠": "196170.KQ",
    "레인보우로보틱스": "277810.KQ",
    "HLB": "028300.KQ",
    "펄어비스": "263750.KQ",
    "리노공업": "058470.KQ",
    "셀트리온제약": "068760.KQ",
    # ── 미국 ──
    "애플": "AAPL",
    "APPLE": "AAPL",
    "엔비디아": "NVDA",
    "NVIDIA": "NVDA",
    "마이크로소프트": "MSFT",
    "MICROSOFT": "MSFT",
    "알파벳": "GOOGL",
    "구글": "GOOGL",
    "GOOGLE": "GOOGL",
    "아마존": "AMZN",
    "AMAZON": "AMZN",
    "메타": "META",
    "테슬라": "TSLA",
    "TESLA": "TSLA",
    "브로드컴": "AVGO",
    "넷플릭스": "NFLX",
    "NETFLIX": "NFLX",
    "팔란티어": "PLTR",
    "마이크론": "MU",
    "인텔": "INTC",
    "퀄컴": "QCOM",
    "AMD": "AMD",
    "ASML": "ASML",
    "TSMC ADR": "TSM",
    "버크셔해서웨이": "BRK-B",
    "JP모건": "JPM",
    "비자": "V",
    "마스터카드": "MA",
    "월마트": "WMT",
    "코스트코": "COST",
    "코카콜라": "KO",
    "펩시": "PEP",
    "디즈니": "DIS",
    "나이키": "NKE",
    "스타벅스": "SBUX",
    "맥도날드": "MCD",
    "보잉": "BA",
    "엑슨모빌": "XOM",
    "일라이릴리": "LLY",
    "존슨앤존슨": "JNJ",
    "코인베이스": "COIN",
    "리비안": "RIVN",
    "아이온큐": "IONQ",
    "SPY": "SPY",
    "QQQ": "QQQ",
    "SOXX": "SOXX",
    "TQQQ": "TQQQ",
    # ── 일본 ──
    "토요타": "7203.T",
    "소니": "6758.T",
    "닌텐도": "7974.T",
    "소프트뱅크그룹": "9984.T",
    "키엔스": "6861.T",
    "도쿄일렉트론": "8035.T",
    # ── 중국 / 홍콩 / 대만 ──
    "텐센트": "0700.HK",
    "알리바바": "9988.HK",
    "샤오미": "1810.HK",
    "BYD": "1211.HK",
    "메이퇀": "3690.HK",
    "귀주모태": "600519.SS",
    "TSMC": "2330.TW",
    "대만반도체": "2330.TW",
    "폭스콘": "2317.TW",
    # ── 유럽 ──
    "노보노디스크": "NVO",
    "SAP": "SAP.DE",
    "지멘스": "SIE.DE",
    "LVMH": "MC.PA",
    "에르메스": "RMS.PA",
    "셸": "SHEL.L",
}

# 한국 시장 (종합 판단에 사용)
INDICES = {"KOSPI": "^KS11", "KOSDAQ": "^KQ11"}

# 해외 지수
GLOBAL_INDICES = {
    "S&P 500": "^GSPC",
    "NASDAQ": "^IXIC",
    "다우존스": "^DJI",
    "러셀 2000": "^RUT",
    "필라델피아 반도체": "^SOX",
    "닛케이 225": "^N225",
    "항셍": "^HSI",
    "상해종합": "000001.SS",
    "대만 가권": "^TWII",
    "영국 FTSE 100": "^FTSE",
    "독일 DAX": "^GDAXI",
    "프랑스 CAC 40": "^FCHI",
}

# 접미사별 통화 표시: (기호, 앞/뒤, 소수점 자리)
CURRENCY_BY_SUFFIX = {
    ".KS": ("원", "suffix", 0),
    ".KQ": ("원", "suffix", 0),
    ".T": ("엔", "suffix", 0),
    ".HK": ("HK$", "prefix", 2),
    ".SS": ("¥", "prefix", 2),
    ".SZ": ("¥", "prefix", 2),
    ".TW": ("NT$", "prefix", 2),
    ".TWO": ("NT$", "prefix", 2),
    ".L": ("p", "suffix", 2),  # 영국은 펜스 단위
    ".DE": ("€", "prefix", 2),
    ".PA": ("€", "prefix", 2),
    ".AS": ("€", "prefix", 2),
    ".MI": ("€", "prefix", 2),
    ".MC": ("€", "prefix", 2),
    ".TO": ("C$", "prefix", 2),
    ".AX": ("A$", "prefix", 2),
}


def is_korean(ticker: str) -> bool:
    return ticker.upper().endswith((".KS", ".KQ"))


def market_label(ticker: str) -> str:
    t = ticker.upper()
    if t.startswith("^"):
        return "지수"
    for suf, name in (
        (".KS", "코스피"),
        (".KQ", "코스닥"),
        (".T", "일본"),
        (".HK", "홍콩"),
        (".SS", "중국(상해)"),
        (".SZ", "중국(선전)"),
        (".TW", "대만"),
        (".TWO", "대만"),
        (".L", "영국"),
        (".DE", "독일"),
        (".PA", "프랑스"),
    ):
        if t.endswith(suf):
            return name
    return "미국/기타"


def price_currency(ticker: str) -> str:
    """가격 필터용 통화 구분: KRW(원) / USD(달러) / OTHER(그 외 통화)."""
    t = ticker.upper()
    if t.endswith((".KS", ".KQ")):
        return "KRW"
    if "." not in t and not t.startswith("^"):
        return "USD"
    return "OTHER"


def fmt_price(v, ticker: str) -> str:
    if v is None or pd.isna(v):
        return "-"
    t = ticker.upper()
    if t.startswith("^"):
        return f"{v:,.2f}"
    for suf, (sym, pos, dec) in CURRENCY_BY_SUFFIX.items():
        if t.endswith(suf):
            body = f"{v:,.{dec}f}"
            return f"{sym}{body}" if pos == "prefix" else f"{body}{sym}"
    return f"${v:,.2f}"  # 접미사 없음 → 미국 달러로 간주


# ──────────────────────────────────────────────
# 데이터 로딩
# ──────────────────────────────────────────────
@st.cache_data(ttl=600, show_spinner=False)
def load(ticker: str, period: str = "2y") -> pd.DataFrame:
    try:
        df = yf.download(ticker, period=period, auto_adjust=True, progress=False)
    except Exception:
        return pd.DataFrame()
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    if "Close" not in df.columns:
        return pd.DataFrame()
    df = df.dropna(subset=["Close"])
    return df


# ──────────────────────────────────────────────
# PER / PBR
# ──────────────────────────────────────────────
def _to_float(v):
    """'12.34배', '1,234.5', 'N/A' 같은 문자열을 float로 변환 (실패 시 None)."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"-?\d[\d,]*\.?\d*", str(v))
    if not m:
        return None
    try:
        return float(m.group().replace(",", ""))
    except ValueError:
        return None


def _find_by_code(obj, code: str):
    """JSON 어디에 있든 {"code": "per", "value": ...} 형태의 항목을 찾아 value를 반환."""
    if isinstance(obj, dict):
        c = str(obj.get("code") or obj.get("key") or "").strip().lower()
        if c == code and "value" in obj:
            return obj["value"]
        for v in obj.values():
            found = _find_by_code(v, code)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for v in obj:
            found = _find_by_code(v, code)
            if found is not None:
                return found
    return None


def _fetch_naver(code: str):
    url = f"https://m.stock.naver.com/api/stock/{code}/integration"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    per = pbr = None

    # 1순위: 리스트 형태 (totalInfos / totalInfo) 안의 code == per / pbr
    for key in ("totalInfos", "totalInfo"):
        info = data.get(key)
        if isinstance(info, list):
            per = _to_float(_find_by_code(info, "per"))
            pbr = _to_float(_find_by_code(info, "pbr"))
        elif isinstance(info, dict):
            per = _to_float(info.get("per"))
            pbr = _to_float(info.get("pbr"))
        if per is not None or pbr is not None:
            return per, pbr

    # 2순위: 응답 전체를 훑어서 찾기
    per = _to_float(_find_by_code(data, "per"))
    pbr = _to_float(_find_by_code(data, "pbr"))
    return per, pbr


def _fetch_yahoo(ticker: str):
    try:
        info = yf.Ticker(ticker).info or {}
    except Exception:
        return None, None
    per = _to_float(info.get("trailingPE"))
    pbr = _to_float(info.get("priceToBook"))
    return per, pbr


@st.cache_data(ttl=1800, show_spinner=False)
def get_fundamentals(ticker: str):
    """PER, PBR, 출처를 반환. 한국 종목은 네이버 금융 → 실패 시 야후, 해외 종목은 야후 파이낸스."""
    code = ticker.split(".")[0]
    per = pbr = None
    source = None

    if is_korean(ticker) and code.isdigit():
        try:
            per, pbr = _fetch_naver(code)
            if per is not None or pbr is not None:
                source = "네이버 금융"
        except Exception:
            pass

    if per is None or pbr is None:
        y_per, y_pbr = _fetch_yahoo(ticker)
        if per is None and y_per is not None:
            per = y_per
            source = source or "야후 파이낸스"
        if pbr is None and y_pbr is not None:
            pbr = y_pbr
            source = source or "야후 파이낸스"

    return per, pbr, source


# ──────────────────────────────────────────────
# 지표 계산
# ──────────────────────────────────────────────
def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["Close"]
    for n in (20, 60, 120):
        df[f"MA{n}"] = c.rolling(n).mean()

    delta = c.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rs = gain / loss.where(loss != 0)
    df["RSI"] = 100 - 100 / (1 + rs)

    ema12 = c.ewm(span=12, adjust=False).mean()
    ema26 = c.ewm(span=26, adjust=False).mean()
    df["MACD"] = ema12 - ema26
    df["MACD_SIGNAL"] = df["MACD"].ewm(span=9, adjust=False).mean()
    return df


def trend_score(df: pd.DataFrame):
    last = df.iloc[-1]
    reasons = []
    score = 0

    checks = [
        (last["Close"] > last["MA20"], "종가가 20일선 위", "종가가 20일선 아래"),
        (last["Close"] > last["MA60"], "종가가 60일선 위", "종가가 60일선 아래"),
        (last["Close"] > last["MA120"], "종가가 120일선 위", "종가가 120일선 아래"),
        (last["MA20"] > last["MA60"], "20일선 > 60일선 (정배열)", "20일선 < 60일선"),
        (last["MA60"] > last["MA120"], "60일선 > 120일선 (정배열)", "60일선 < 120일선"),
    ]
    for ok, good, bad in checks:
        score += int(bool(ok))
        reasons.append(("✅ " + good) if ok else ("❌ " + bad))

    ma60_prev = df["MA60"].iloc[-21] if len(df) > 21 else float("nan")
    rising = last["MA60"] > ma60_prev
    score += int(bool(rising))
    reasons.append("✅ 60일선 상승 중" if rising else "❌ 60일선 하락 중")
    return score, reasons


def label_from_score(score: float):
    if score >= 5:
        return "상승장", "🟢", "#16a34a"
    if score >= 4:
        return "약한 상승", "🟢", "#65a30d"
    if score >= 3:
        return "횡보 / 혼조", "🟡", "#ca8a04"
    if score >= 2:
        return "약한 하락", "🔴", "#ea580c"
    return "하락장", "🔴", "#dc2626"


def pct_change(df: pd.DataFrame, days: int):
    if len(df) <= days:
        return None
    return (df["Close"].iloc[-1] / df["Close"].iloc[-1 - days] - 1) * 100


def fmt_pct(v):
    return "-" if v is None else f"{v:+.2f}%"


def fmt_ratio(v, suffix="배"):
    return "-" if v is None else f"{v:.2f}{suffix}"


# ──────────────────────────────────────────────
# 차트
# ──────────────────────────────────────────────
PERIODS = {"6개월": 126, "1년": 250, "3년": 750, "5년": 1250, "10년": 2500}

# ──────────────────────────────────────────────
# 과거 추세 구간 (날짜별 점수 → 상승장 / 횡보 / 하락장)
# ──────────────────────────────────────────────
REGIME_STYLE = {
    "상승장": ("🟢", "rgba(22,163,74,0.13)"),
    "횡보": ("🟡", "rgba(202,138,4,0.12)"),
    "하락장": ("🔴", "rgba(220,38,38,0.13)"),
}


def trend_score_series(df: pd.DataFrame) -> pd.Series:
    """trend_score와 같은 6가지 기준을 매일 계산해서 점수(0~6) 시리즈로 반환."""
    c = df["Close"]
    m20, m60, m120 = df["MA20"], df["MA60"], df["MA120"]
    m60_prev = m60.shift(20)
    score = (
        (c > m20).astype(int)
        + (c > m60).astype(int)
        + (c > m120).astype(int)
        + (m20 > m60).astype(int)
        + (m60 > m120).astype(int)
        + (m60 > m60_prev).astype(int)
    )
    return score.where(m120.notna() & m60_prev.notna())


def regime_of(score: float) -> str:
    if score >= 4:
        return "상승장"
    if score == 3:
        return "횡보"
    return "하락장"


def build_regimes(df: pd.DataFrame, min_days: int = 10):
    """연속된 같은 추세를 구간으로 묶는다. min_days보다 짧은 구간은 옆 구간에 합쳐 잔떨림을 줄인다."""
    s = trend_score_series(df).dropna()
    if s.empty:
        return []
    dates = s.index
    segs = []  # [추세, 시작 위치, 끝 위치]
    for i, v in enumerate(s.values):
        r = regime_of(v)
        if segs and segs[-1][0] == r:
            segs[-1][2] = i
        else:
            segs.append([r, i, i])

    while len(segs) > 1:
        short = [k for k, sg in enumerate(segs) if sg[2] - sg[1] + 1 < min_days]
        if not short:
            break
        k = min(short, key=lambda j: segs[j][2] - segs[j][1])
        if k > 0:
            segs[k - 1][2] = segs[k][2]
        else:
            segs[1][1] = segs[0][1]
        del segs[k]
        merged = []
        for sg in segs:
            if merged and merged[-1][0] == sg[0]:
                merged[-1][2] = sg[2]
            else:
                merged.append(sg)
        segs = merged

    closes = df["Close"]
    out = []
    for r, a, b in segs:
        start, end = dates[a], dates[b]
        ret = (closes.loc[end] / closes.loc[start] - 1) * 100
        out.append(
            {"regime": r, "start": start, "end": end, "days": b - a + 1, "ret": float(ret)}
        )
    return out


def history_section(regimes, df: pd.DataFrame, days: int):
    """선택한 기간의 추세 비중과 구간별 이력 표를 보여준다."""
    if not regimes:
        st.caption("과거 추세를 계산할 데이터가 부족합니다.")
        return

    view_idx = df.tail(days).index
    vs = view_idx[0]
    counts = {"상승장": 0, "횡보": 0, "하락장": 0}
    rows = []
    for i, sg in enumerate(regimes):
        if sg["end"] < vs:
            continue
        in_view = int(((view_idx >= sg["start"]) & (view_idx <= sg["end"])).sum())
        counts[sg["regime"]] += in_view
        ongoing = i == len(regimes) - 1
        rows.append(
            {
                "추세": f"{REGIME_STYLE[sg['regime']][0]} {sg['regime']}",
                "시작일": sg["start"].strftime("%Y-%m-%d"),
                "종료일": "진행 중" if ongoing else sg["end"].strftime("%Y-%m-%d"),
                "기간(거래일)": sg["days"],
                "구간 수익률": fmt_pct(sg["ret"]),
            }
        )

    total = sum(counts.values())
    if total > 0:
        cols = st.columns(3)
        for col, (r, n) in zip(cols, counts.items()):
            col.metric(f"{REGIME_STYLE[r][0]} {r} 비중", f"{n / total * 100:.0f}%")

    st.dataframe(pd.DataFrame(rows[::-1]), hide_index=True, use_container_width=True)
    st.caption(
        "상승장 = 추세 점수 4~6점, 횡보 = 3점, 하락장 = 0~2점. 10거래일 미만의 짧은 흔들림은 "
        "앞뒤 구간에 합쳤습니다. 이동평균(120일)과 60일선 기울기 계산 때문에 데이터 "
        "맨 앞 약 140거래일은 판단 구간에서 빠집니다."
    )


def price_chart(
    df: pd.DataFrame,
    title: str,
    candle: bool = True,
    show_sub: bool = True,
    days: int = 250,
    regimes=None,
):
    view = df.tail(days)
    if days > 750:  # 3년 초과 구간은 캔들이 너무 빽빽해서 선 차트로 표시
        candle = False
    rows = 3 if show_sub else 1
    heights = [0.6, 0.2, 0.2] if show_sub else [1]
    fig = make_subplots(
        rows=rows,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=heights,
    )

    if regimes:
        vs, ve = view.index[0], view.index[-1]
        for i, sg in enumerate(regimes):
            if sg["end"] < vs:
                continue
            x0 = max(sg["start"], vs)
            x1 = regimes[i + 1]["start"] if i + 1 < len(regimes) else ve
            fig.add_vrect(
                x0=x0,
                x1=x1,
                fillcolor=REGIME_STYLE[sg["regime"]][1],
                line_width=0,
                layer="below",
                row="all",
                col=1,
            )

    if candle and {"Open", "High", "Low"}.issubset(view.columns):
        fig.add_trace(
            go.Candlestick(
                x=view.index,
                open=view["Open"],
                high=view["High"],
                low=view["Low"],
                close=view["Close"],
                name="가격",
                increasing_line_color="#dc2626",
                decreasing_line_color="#2563eb",
            ),
            row=1,
            col=1,
        )
    else:
        fig.add_trace(
            go.Scatter(
                x=view.index, y=view["Close"], name="종가", line=dict(color="#111827")
            ),
            row=1,
            col=1,
        )

    for n, color in ((20, "#f59e0b"), (60, "#10b981"), (120, "#8b5cf6")):
        fig.add_trace(
            go.Scatter(
                x=view.index,
                y=view[f"MA{n}"],
                name=f"MA{n}",
                line=dict(width=1.5, color=color),
            ),
            row=1,
            col=1,
        )

    if show_sub:
        fig.add_trace(
            go.Scatter(
                x=view.index,
                y=view["RSI"],
                name="RSI(14)",
                line=dict(color="#0ea5e9"),
            ),
            row=2,
            col=1,
        )
        fig.add_hline(y=70, line_dash="dot", line_color="#dc2626", row=2, col=1)
        fig.add_hline(y=30, line_dash="dot", line_color="#2563eb", row=2, col=1)

        hist = view["MACD"] - view["MACD_SIGNAL"]
        fig.add_trace(
            go.Bar(
                x=view.index,
                y=hist,
                name="MACD 히스토그램",
                marker_color=["#dc2626" if v >= 0 else "#2563eb" for v in hist],
            ),
            row=3,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=view.index,
                y=view["MACD"],
                name="MACD",
                line=dict(color="#111827", width=1),
            ),
            row=3,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=view.index,
                y=view["MACD_SIGNAL"],
                name="Signal",
                line=dict(color="#f97316", width=1),
            ),
            row=3,
            col=1,
        )

    fig.update_layout(
        title=title,
        height=720 if show_sub else 420,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", y=1.02, x=0),
        margin=dict(l=10, r=10, t=60, b=10),
    )
    return fig


# ──────────────────────────────────────────────
# 상승장 종목 추천 (스캐너)
# ──────────────────────────────────────────────
ETF_TICKERS = {"SPY", "QQQ", "SOXX", "TQQQ"}


# 시장 전체에서 종목을 자동으로 찾기 위한 설정: 표시 이름 → (야후 지역코드, 거래소 코드들)
SCREEN_MARKETS = {
    "코스피": ("kr", ["KSC"]),
    "코스닥": ("kr", ["KOE"]),
    "미국/기타": ("us", ["NMS", "NYQ"]),
    "일본": ("jp", ["JPX"]),
    "홍콩": ("hk", ["HKG"]),
    "대만": ("tw", ["TAI"]),
}

# 네이버 금융 시가총액 순위를 쓰는 시장: 표시 이름 → (네이버 시장코드, 야후 접미사)
NAVER_MARKETS = {
    "코스피": ("KOSPI", ".KS"),
    "코스닥": ("KOSDAQ", ".KQ"),
}


def _naver_marketcap(market: str, limit: int) -> dict:
    """네이버 금융 시가총액 순위 → {야후 티커: 종목명}. 한국 시장 전용."""
    naver_code, suffix = NAVER_MARKETS[market]
    out = {}
    page = 1
    while len(out) < limit and page <= 20:
        url = (
            f"https://m.stock.naver.com/api/stocks/marketValue/{naver_code}"
            f"?page={page}&pageSize=100"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        stocks = data.get("stocks") or []
        if not stocks:
            break
        before = len(out)
        for s in stocks:
            code = str(s.get("itemCode") or "").strip()
            nm = s.get("stockName")
            if code and nm and code.isdigit() and len(code) == 6:
                out.setdefault(code + suffix, nm)
        if len(out) == before:  # 새로 추가된 종목이 없으면 중단
            break
        page += 1
    return dict(list(out.items())[:limit])


def _yahoo_screen(market: str, limit: int) -> dict:
    """야후 파이낸스 스크리너로 시가총액 상위 종목을 가져온다. 실패 시 예외 발생."""
    from yfinance import EquityQuery

    region, exchanges = SCREEN_MARKETS[market]
    q = EquityQuery(
        "and",
        [
            EquityQuery("eq", ["region", region]),
            EquityQuery("is-in", ["exchange", *exchanges]),
        ],
    )
    out = {}
    offset = 0
    while len(out) < limit:
        size = min(250, limit - len(out))
        r = yf.screen(
            q,
            offset=offset,
            size=size,
            sortField="intradaymarketcap",
            sortAsc=False,
        )
        quotes = (r or {}).get("quotes", [])
        if not quotes:
            break
        for x in quotes:
            sym = x.get("symbol")
            if sym and str(x.get("quoteType", "EQUITY")).upper() == "EQUITY":
                out[sym] = x.get("shortName") or x.get("longName") or sym
        offset += len(quotes)
    return out


def _sp500_fallback(limit: int) -> dict:
    """야후 스크리너가 실패했을 때 위키피디아의 S&P 500 목록으로 대체."""
    import io

    req = urllib.request.Request(
        "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8")
    t = pd.read_html(io.StringIO(html))[0]
    out = {}
    for sym, nm in zip(t["Symbol"], t["Security"]):
        out[str(sym).replace(".", "-")] = str(nm)
        if len(out) >= limit:
            break
    return out


@st.cache_data(ttl=3600, show_spinner=False)
def _discover_cached(market: str, limit: int) -> dict:
    """시장별 상위 종목 {티커: 이름}. 모두 실패하면 예외를 던져서 '실패 결과'가 캐시되지 않게 한다."""
    errors = []
    out = {}

    # 1) 한국: 네이버 금융 시가총액 순위 (가장 안정적)
    if market in NAVER_MARKETS:
        try:
            out = _naver_marketcap(market, limit)
        except Exception as e:
            errors.append(f"네이버 {type(e).__name__}: {e}")

    # 2) 야후 스크리너
    if not out and market in SCREEN_MARKETS:
        try:
            out = _yahoo_screen(market, limit)
            if not out:
                errors.append("야후 스크리너 결과가 비어 있음")
        except Exception as e:
            errors.append(f"야후 {type(e).__name__}: {e}")

    # 3) 미국: 위키피디아 S&P 500
    if not out and market == "미국/기타":
        try:
            out = _sp500_fallback(limit)
        except Exception as e:
            errors.append(f"위키 {type(e).__name__}: {e}")

    if not out:
        raise RuntimeError(" / ".join(errors) or "알 수 없는 오류")
    return out


def discover_tickers(market: str, limit: int):
    """(종목 dict, 에러 메시지) 반환. 성공한 결과만 1시간 캐시된다."""
    try:
        return _discover_cached(market, limit), ""
    except Exception as e:
        return {}, str(e)


def build_universe(include_etf: bool = False) -> dict:
    """STOCKS 사전에서 중복(한글/영문 별칭)을 제거해 {티커: 대표이름} 반환."""
    uni = {}
    for name, tk in STOCKS.items():
        if tk in uni:
            continue
        if not include_etf and tk in ETF_TICKERS:
            continue
        uni[tk] = name
    return uni


def _extract_one(raw: pd.DataFrame, tk: str) -> pd.DataFrame:
    """yf.download(group_by='ticker') 결과에서 한 종목만 뽑아낸다."""
    if raw is None or raw.empty:
        return pd.DataFrame()
    try:
        if isinstance(raw.columns, pd.MultiIndex):
            if tk in raw.columns.get_level_values(0):
                d = raw[tk]
            elif tk in raw.columns.get_level_values(1):
                d = raw.xs(tk, axis=1, level=1)
            else:
                return pd.DataFrame()
        else:
            d = raw
        d = d.dropna(subset=["Close"])
    except Exception:
        return pd.DataFrame()
    return d


def analyze_stock(df: pd.DataFrame):
    """한 종목의 추세/모멘텀 지표와 추천 점수(0~100)를 계산. 데이터가 부족하면 None."""
    if df is None or len(df) < 150 or "Close" not in df.columns:
        return None
    df = add_indicators(df)
    score, _ = trend_score(df)
    series = trend_score_series(df).dropna()
    last = df.iloc[-1]
    if pd.isna(last["RSI"]) or pd.isna(last["MA120"]):
        return None

    r1, r3, r6 = pct_change(df, 21), pct_change(df, 63), pct_change(df, 126)
    hi = df["Close"].tail(252).max()
    from_high = (last["Close"] / hi - 1) * 100
    rsi = float(last["RSI"])
    macd_up = bool(last["MACD"] > last["MACD_SIGNAL"])

    vol_ratio = None
    if "Volume" in df.columns:
        v = df["Volume"]
        if v.tail(20).mean() > 0:
            vol_ratio = float(v.tail(5).mean() / v.tail(20).mean())

    # 최근 20거래일 사이에 상승장(4점↑)으로 막 전환했는지
    fresh = bool(
        len(series) > 21 and series.iloc[-1] >= 4 and series.iloc[-21] < 4
    )

    # 추천 점수 (100점): 추세 40 + 3개월 모멘텀 20 + 고점 근접도 15 + MACD 10 + RSI 15
    s_trend = score / 6 * 40
    s_mom = min(max(r3 or 0, 0), 40) / 40 * 20
    s_high = max(0.0, 1 - abs(from_high) / 20) * 15
    s_macd = 10 if macd_up else 0
    if 50 <= rsi <= 70:
        s_rsi = 15
    elif 40 <= rsi < 50 or 70 < rsi <= 80:
        s_rsi = 8
    else:
        s_rsi = 0
    reco = s_trend + s_mom + s_high + s_macd + s_rsi

    return {
        "점수": int(score),
        "추천점수": round(float(reco), 1),
        "현재가": float(last["Close"]),
        "1개월": r1,
        "3개월": r3,
        "6개월": r6,
        "고점대비": float(from_high),
        "RSI": round(rsi, 1),
        "MACD상승": macd_up,
        "거래량배수": vol_ratio,
        "신규전환": fresh,
    }


@st.cache_data(ttl=1800, show_spinner=False)
def scan_universe(tickers: tuple, names: tuple) -> pd.DataFrame:
    """티커 목록을 40개씩 묶어 내려받고 분석한다. 결과는 30분간 캐시."""
    rows = []
    name_of = dict(zip(tickers, names))
    for i in range(0, len(tickers), 40):
        chunk = list(tickers[i : i + 40])
        try:
            raw = yf.download(
                chunk,
                period="1y",
                auto_adjust=True,
                progress=False,
                group_by="ticker",
                threads=True,
            )
        except Exception:
            continue
        for tk in chunk:
            res = analyze_stock(_extract_one(raw, tk))
            if res:
                res.update({"종목": name_of[tk], "티커": tk, "시장": market_label(tk)})
                rows.append(res)
    return pd.DataFrame(rows)


# ──────────────────────────────────────────────
# 종목 검색
# ──────────────────────────────────────────────
TICKER_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-=]{0,11}$|^\^[A-Z0-9.\-]{1,12}$")


def resolve_ticker(query: str):
    q = query.strip()
    if not q:
        return None, None
    key = q.replace(" ", "").upper()

    # 1) 사전에 있는 이름
    for name, tk in STOCKS.items():
        if name.replace(" ", "").upper() == key:
            return name, tk

    # 2) 6자리 숫자 → 한국 종목코드
    if key.isdigit() and len(key) == 6:
        for suffix in (".KS", ".KQ"):
            if not load(key + suffix, "6mo").empty:
                return key, key + suffix

    # 3) 거래소 접미사가 붙은 티커 (7203.T, 0700.HK, 005930.KS ...)
    if "." in key and TICKER_RE.match(key):
        if not load(key, "6mo").empty:
            return key, key

    # 4) 접미사 없는 티커 (AAPL, NVDA, ^GSPC ...) → 야후에 바로 조회
    if not key.isdigit() and TICKER_RE.match(key):
        if not load(key, "6mo").empty:
            return key, key

    # 5) 이름 일부만 입력한 경우
    matches = [(n, t) for n, t in STOCKS.items() if key in n.replace(" ", "").upper()]
    if matches:
        return matches[0]

    # 6) 야후 파이낸스 검색 (전 세계 종목)
    try:
        res = yf.Search(q, max_results=10).quotes
        for r in res:
            sym = r.get("symbol", "")
            qtype = str(r.get("quoteType", "")).upper()
            if sym and qtype in ("EQUITY", "ETF", "INDEX", ""):
                return r.get("shortname") or r.get("longname") or sym, sym
    except Exception:
        pass
    return None, None


# ──────────────────────────────────────────────
# 지수 카드 / 차트 (한국·해외 탭 공용)
# ──────────────────────────────────────────────
def load_indices(mapping: dict) -> dict:
    out = {}
    for name, tk in mapping.items():
        d = load(tk, "10y")
        if not d.empty and len(d) > 130:
            out[name] = add_indicators(d)
    return out


def index_card(name: str, d: pd.DataFrame, sc: int, reasons: list):
    lb, ic, _ = label_from_score(sc)
    last = d["Close"].iloc[-1]
    chg1d = pct_change(d, 1)
    st.subheader(f"{name}  {ic} {lb}")
    st.metric("현재 지수", f"{last:,.2f}", fmt_pct(chg1d))
    m1, m2, m3 = st.columns(3)
    m1.metric("1개월", fmt_pct(pct_change(d, 21)))
    m2.metric("3개월", fmt_pct(pct_change(d, 63)))
    m3.metric("6개월", fmt_pct(pct_change(d, 126)))
    hi, lo = d["Close"].tail(252).max(), d["Close"].tail(252).min()
    st.caption(
        f"52주 고점 대비 {(last / hi - 1) * 100:+.1f}% · "
        f"52주 저점 대비 {(last / lo - 1) * 100:+.1f}%"
    )
    with st.expander(f"판단 근거 ({sc}/6점)"):
        for r in reasons:
            st.write(r)


def index_charts(idx_data: dict, key_prefix: str):
    period_label = st.radio(
        "차트 기간",
        list(PERIODS.keys()),
        index=1,
        horizontal=True,
        key=f"{key_prefix}_period",
    )
    show_hist = st.checkbox(
        "과거 추세 구간을 배경색으로 표시", value=True, key=f"{key_prefix}_hist"
    )
    st.caption("배경색: 🟢 상승장 · 🟡 횡보 · 🔴 하락장 (그 시점의 추세 점수 기준)")
    for name, d in idx_data.items():
        regimes = build_regimes(d)
        st.plotly_chart(
            price_chart(
                d,
                f"{name} 지수 ({period_label})",
                candle=False,
                show_sub=False,
                days=PERIODS[period_label],
                regimes=regimes if show_hist else None,
            ),
            use_container_width=True,
            key=f"{key_prefix}_chart_{name}",
        )
        with st.expander(f"📜 {name} 과거 추세 이력", expanded=True):
            history_section(regimes, d, PERIODS[period_label])


CRITERIA_INFO = (
    "**판단 기준** (6점 만점): 종가 > 20/60/120일선 (각 1점), "
    "20일선 > 60일선, 60일선 > 120일선, 60일선 상승 중 (각 1점).  \n"
    "5~6점 상승장 · 4점 약한 상승 · 3점 횡보 · 2점 약한 하락 · 0~1점 하락장"
)

# ──────────────────────────────────────────────
# UI
# ──────────────────────────────────────────────
st.title("📈 글로벌 주식 시장 추세 분석")
st.caption(
    "야후 파이낸스 데이터 기반 · 이동평균선으로 판단한 참고용 지표이며 투자 권유가 아닙니다."
)

tab_market, tab_global, tab_stock, tab_reco = st.tabs(
    [
        "🏛️ 한국 시장 (KOSPI / KOSDAQ)",
        "🌏 해외 시장 지수",
        "🔍 종목 추세 검색 (국내·해외)",
        "🚀 상승장 종목 추천",
    ]
)

# ── 한국 시장 탭 ───────────────────────────────
with tab_market:
    with st.spinner("지수 데이터 불러오는 중..."):
        idx_data = load_indices(INDICES)

    if not idx_data:
        st.error("지수 데이터를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.")
    else:
        scores = {n: trend_score(d) for n, d in idx_data.items()}
        avg = sum(s for s, _ in scores.values()) / len(scores)
        label, icon, color = label_from_score(round(avg))

        st.markdown(
            f"<div style='padding:22px;border-radius:14px;background:{color}20;"
            f"border:2px solid {color};text-align:center'>"
            f"<div style='font-size:15px;color:#6b7280'>현재 한국 시장 종합 판단</div>"
            f"<div style='font-size:42px;font-weight:800;color:{color}'>{icon} {label}</div>"
            f"<div style='font-size:14px;color:#6b7280'>추세 점수 평균 {avg:.1f} / 6</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        st.write("")

        cols = st.columns(len(idx_data))
        for col, (name, d) in zip(cols, idx_data.items()):
            sc, reasons = scores[name]
            with col:
                index_card(name, d, sc, reasons)

        index_charts(idx_data, "market")
        st.info(CRITERIA_INFO)

# ── 해외 시장 탭 ───────────────────────────────
with tab_global:
    picked = st.multiselect(
        "볼 지수를 선택하세요",
        list(GLOBAL_INDICES.keys()),
        default=["S&P 500", "NASDAQ", "닛케이 225"],
    )
    extra = st.text_input(
        "직접 지수/ETF 티커 추가 (선택)",
        placeholder="예: ^VIX, ^STOXX50E, EWY",
        key="global_extra",
    )

    mapping = {n: GLOBAL_INDICES[n] for n in picked}
    for t in [x.strip().upper() for x in extra.split(",") if x.strip()]:
        mapping[t] = t

    if not mapping:
        st.info("위에서 지수를 하나 이상 선택해 주세요.")
    else:
        with st.spinner("해외 지수 데이터 불러오는 중..."):
            g_data = load_indices(mapping)

        missing = [n for n in mapping if n not in g_data]
        if missing:
            st.warning(f"데이터를 불러오지 못한 항목: {', '.join(missing)}")

        if g_data:
            g_scores = {n: trend_score(d) for n, d in g_data.items()}
            g_avg = sum(s for s, _ in g_scores.values()) / len(g_scores)
            g_label, g_icon, g_color = label_from_score(round(g_avg))
            st.markdown(
                f"<div style='padding:22px;border-radius:14px;background:{g_color}20;"
                f"border:2px solid {g_color};text-align:center'>"
                f"<div style='font-size:15px;color:#6b7280'>선택한 해외 지수 종합 판단</div>"
                f"<div style='font-size:42px;font-weight:800;color:{g_color}'>{g_icon} {g_label}</div>"
                f"<div style='font-size:14px;color:#6b7280'>추세 점수 평균 {g_avg:.1f} / 6</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            st.write("")

            names = list(g_data.keys())
            for i in range(0, len(names), 2):
                cols = st.columns(2)
                for col, name in zip(cols, names[i : i + 2]):
                    sc, reasons = g_scores[name]
                    with col:
                        index_card(name, g_data[name], sc, reasons)

            index_charts(g_data, "global")
            st.info(CRITERIA_INFO)

# ── 종목 탭 ───────────────────────────────────
with tab_stock:
    query = st.text_input(
        "종목명, 종목코드 또는 티커를 입력하세요",
        placeholder="예: 삼성전자, 에코프로, 293490.KQ, 엔비디아, AAPL, 7203.T, 0700.HK",
    )
    st.caption(
        "한국: 종목명 또는 6자리 코드 · 미국: 티커(AAPL, TSLA) · 일본 .T · 홍콩 .HK · "
        "중국 .SS/.SZ · 대만 .TW · 영국 .L · 독일 .DE — 이름으로 안 잡히면 티커로 검색하세요."
    )

    if query:
        with st.spinner("검색 중..."):
            name, ticker = resolve_ticker(query)

        if not ticker:
            st.warning(
                f"'{query}' 종목을 찾지 못했습니다. 종목명을 다시 확인하거나 "
                "티커(예: AAPL, 7203.T) 또는 6자리 종목코드로 검색해 보세요."
            )
        else:
            df = load(ticker, "10y")
            if df.empty or len(df) < 130:
                st.error(
                    "데이터가 부족해 분석할 수 없습니다. "
                    "(상장 6개월 미만이거나 데이터 조회 실패)"
                )
            else:
                per, pbr, fund_src = get_fundamentals(ticker)

                df = add_indicators(df)
                score, reasons = trend_score(df)
                lb, ic, color = label_from_score(score)
                last = df.iloc[-1]

                st.markdown(
                    f"<div style='padding:18px;border-radius:14px;background:{color}20;"
                    f"border:2px solid {color};text-align:center'>"
                    f"<div style='font-size:15px;color:#6b7280'>{name} ({ticker}) · {market_label(ticker)}</div>"
                    f"<div style='font-size:36px;font-weight:800;color:{color}'>{ic} {lb}</div>"
                    f"<div style='font-size:14px;color:#6b7280'>추세 점수 {score} / 6</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                st.write("")

                c1, c2, c3, c4, c5, c6 = st.columns(6)
                c1.metric("현재가", fmt_price(last["Close"], ticker), fmt_pct(pct_change(df, 1)))
                c2.metric("PER", fmt_ratio(per))
                c3.metric("PBR", fmt_ratio(pbr))
                c4.metric("1개월", fmt_pct(pct_change(df, 21)))
                c5.metric("3개월", fmt_pct(pct_change(df, 63)))
                c6.metric("6개월", fmt_pct(pct_change(df, 126)))

                if fund_src:
                    st.caption(f"PER/PBR 출처: {fund_src}")
                else:
                    st.caption(
                        "PER/PBR 데이터를 가져오지 못했습니다. "
                        "(적자 기업·ETF·지수는 PER이 없을 수 있습니다)"
                    )

                hi, lo = df["Close"].tail(252).max(), df["Close"].tail(252).min()
                rsi = last["RSI"]
                macd_up = last["MACD"] > last["MACD_SIGNAL"]

                d1, d2, d3 = st.columns(3)
                d1.metric("52주 고점 대비", f"{(last['Close'] / hi - 1) * 100:+.1f}%")
                d2.metric("52주 저점 대비", f"{(last['Close'] / lo - 1) * 100:+.1f}%")
                rsi_txt = "과매수" if rsi >= 70 else "과매도" if rsi <= 30 else "중립"
                d3.metric("RSI(14)", f"{rsi:.1f}", rsi_txt, delta_color="off")

                left, right = st.columns(2)
                with left:
                    st.markdown("**추세 판단 근거**")
                    for r in reasons:
                        st.write(r)
                with right:
                    st.markdown("**보조 지표**")
                    st.write(
                        "✅ MACD가 시그널선 위 (상승 모멘텀)"
                        if macd_up
                        else "❌ MACD가 시그널선 아래 (하락 모멘텀)"
                    )
                    st.write(
                        f"{'⚠️' if rsi >= 70 or rsi <= 30 else 'ℹ️'} RSI {rsi:.1f} → {rsi_txt}"
                    )
                    if "Volume" in df.columns:
                        vol = df["Volume"]
                        if vol.tail(20).mean() > 0:
                            ratio = vol.iloc[-1] / vol.tail(20).mean()
                            st.write(f"ℹ️ 오늘 거래량은 20일 평균의 {ratio:.1f}배")

                stock_period = st.radio(
                    "차트 기간",
                    list(PERIODS.keys()),
                    index=1,
                    horizontal=True,
                    key="stock_period",
                )
                stock_hist = st.checkbox(
                    "과거 추세 구간을 배경색으로 표시", value=True, key="stock_hist"
                )
                st.caption(
                    "배경색: 🟢 상승장 · 🟡 횡보 · 🔴 하락장 (그 시점의 추세 점수 기준)"
                )
                stock_regimes = build_regimes(df)
                st.plotly_chart(
                    price_chart(
                        df,
                        f"{name} 주가 추세 ({stock_period})",
                        days=PERIODS[stock_period],
                        regimes=stock_regimes if stock_hist else None,
                    ),
                    use_container_width=True,
                )
                with st.expander("📜 과거 추세 이력", expanded=True):
                    history_section(stock_regimes, df, PERIODS[stock_period])

# ── 상승장 종목 추천 탭 ─────────────────────────
with tab_reco:
    st.markdown(
        "종목 사전에 등록된 종목을 한 번에 스캔해서, **지금 상승장(추세 점수 높음)인 종목**을 "
        "추천 점수 순으로 보여줍니다."
    )

    f1, f2, f3 = st.columns(3)
    min_score = f1.slider("최소 추세 점수 (6점 만점)", 4, 6, 5, key="reco_min_score")
    max_rsi = f2.slider("RSI 상한 (과열 제외)", 60, 90, 75, key="reco_max_rsi")
    top_n = f3.slider("최대 표시 종목 수", 5, 50, 20, key="reco_top_n")

    g1, g2 = st.columns(2)
    need_macd = g1.checkbox("MACD가 시그널선 위인 종목만", value=True, key="reco_macd")
    only_fresh = g2.checkbox("최근 한 달 내 상승장 전환 종목만", value=False, key="reco_fresh")

    all_markets = ["코스피", "코스닥", "미국/기타", "일본", "홍콩", "중국(상해)", "대만", "영국", "독일", "프랑스"]
    sel_markets = st.multiselect(
        "시장 선택", all_markets, default=["코스피", "코스닥", "미국/기타"], key="reco_markets"
    )
    extra_t = st.text_input(
        "스캔에 추가할 티커 (선택, 쉼표로 구분)",
        placeholder="예: 293490.KQ, AMD, 7203.T",
        key="reco_extra",
    )

    scope = st.radio(
        "스캔 범위",
        ["등록된 종목만", "시장 전체에서 자동 탐색 (시가총액 상위)", "등록 종목 + 자동 탐색"],
        index=2,
        horizontal=True,
        key="reco_scope",
    )
    per_market = st.slider(
        "시장별 자동 탐색 종목 수 (시가총액 상위 N개)",
        50,
        500,
        150,
        step=50,
        key="reco_per_market",
        disabled=scope == "등록된 종목만",
    )
    st.caption(
        "자동 탐색은 코드에 없는 종목까지 시가총액 순으로 불러옵니다 "
        "(코스피·코스닥은 네이버 금융, 그 외는 야후 파이낸스). "
        "종목 수가 많을수록 스캔 시간이 길어집니다 (수백 종목 기준 수 분)."
    )

    st.markdown("**💰 가격 범위 설정** (0이면 제한 없음)")
    p1, p2, p3, p4 = st.columns(4)
    krw_min = p1.number_input("최소 가격 (원)", min_value=0, value=0, step=10000, key="reco_krw_min")
    krw_max = p2.number_input("최대 가격 (원)", min_value=0, value=0, step=10000, key="reco_krw_max")
    usd_min = p3.number_input("최소 가격 ($)", min_value=0.0, value=0.0, step=10.0, key="reco_usd_min")
    usd_max = p4.number_input("최대 가격 ($)", min_value=0.0, value=0.0, step=10.0, key="reco_usd_max")
    st.caption(
        "원 범위는 코스피·코스닥 종목에, 달러 범위는 미국 종목에 적용됩니다. "
        "일본·홍콩·유럽 등 다른 통화 종목에는 가격 범위가 적용되지 않습니다."
    )

    if st.button("🔎 상승장 종목 찾기", type="primary", key="reco_run"):
        uni = {}
        if scope != "시장 전체에서 자동 탐색 (시가총액 상위)":
            uni.update(build_universe())  # 한글 이름이 있는 등록 종목이 우선
        if scope != "등록된 종목만":
            failed = []
            with st.spinner("시장별 종목 목록 불러오는 중..."):
                for m in sel_markets:
                    if m not in SCREEN_MARKETS:
                        continue
                    found, err = discover_tickers(m, per_market)
                    if not found:
                        failed.append(f"{m} → {err}" if err else m)
                    for t, n in found.items():
                        uni.setdefault(t, n)
            if failed:
                st.warning(
                    "일부 시장의 종목 목록을 자동으로 가져오지 못했습니다. "
                    "해당 시장은 등록된 종목만 스캔합니다.\n\n"
                    + "\n".join(f"- {x}" for x in failed)
                    + "\n\n(야후 쪽 오류라면 `pip install -U yfinance`로 업데이트해 보세요)"
                )
        for t in [x.strip().upper() for x in extra_t.split(",") if x.strip()]:
            uni.setdefault(t, t)
        uni = {t: n for t, n in uni.items() if market_label(t) in sel_markets}

        if not uni:
            st.warning("스캔할 종목이 없습니다. 시장을 하나 이상 선택해 주세요.")
        else:
            with st.spinner(f"{len(uni)}개 종목 분석 중... (처음엔 1~2분 걸릴 수 있어요)"):
                st.session_state["reco_df"] = scan_universe(
                    tuple(uni.keys()), tuple(uni.values())
                )

    res = st.session_state.get("reco_df")
    if res is not None:
        if res.empty:
            st.error("데이터를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.")
        else:
            f = res[
                (res["점수"] >= min_score)
                & (res["RSI"] <= max_rsi)
                & (res["시장"].isin(sel_markets))
            ]

            def _in_range(row):
                cur = price_currency(row["티커"])
                if cur == "KRW":
                    lo, hi = krw_min, krw_max
                elif cur == "USD":
                    lo, hi = usd_min, usd_max
                else:
                    return True
                if lo and row["현재가"] < lo:
                    return False
                if hi and row["현재가"] > hi:
                    return False
                return True

            if not f.empty:
                f = f[f.apply(_in_range, axis=1)]
            if need_macd:
                f = f[f["MACD상승"]]
            if only_fresh:
                f = f[f["신규전환"]]
            f = f.sort_values("추천점수", ascending=False).head(top_n).reset_index(drop=True)

            st.caption(
                f"스캔 {len(res)}종목 중 조건에 맞는 종목 {len(f)}개 "
                f"(상승장 {int((res['점수'] >= 5).sum())}개 · 약한 상승 이상 {int((res['점수'] >= 4).sum())}개)"
            )

            if f.empty:
                st.info("조건에 맞는 종목이 없습니다. 최소 점수를 낮추거나 RSI 상한을 올려 보세요.")
            else:
                show = pd.DataFrame(
                    {
                        "순위": f.index + 1,
                        "종목": f["종목"],
                        "티커": f["티커"],
                        "시장": f["시장"],
                        "현재가": [fmt_price(p, t) for p, t in zip(f["현재가"], f["티커"])],
                        "추세 점수": f["점수"].astype(str) + " / 6",
                        "추천 점수": f["추천점수"],
                        "1개월": f["1개월"].map(fmt_pct),
                        "3개월": f["3개월"].map(fmt_pct),
                        "6개월": f["6개월"].map(fmt_pct),
                        "52주 고점 대비": f["고점대비"].map(lambda v: f"{v:+.1f}%"),
                        "RSI": f["RSI"],
                        "신호": [
                            ("🆕 신규 전환 " if n else "") + ("⚠️ 과열 " if r >= 70 else "")
                            for n, r in zip(f["신규전환"], f["RSI"])
                        ],
                    }
                )
                st.dataframe(show, hide_index=True, use_container_width=True)
                st.caption(
                    "추천 점수(100점) = 추세 점수 40 + 3개월 상승률 20 + 52주 고점 근접도 15 + "
                    "MACD 10 + RSI 안정 구간(50~70) 15. 🆕 = 최근 20거래일 내 상승장으로 전환, "
                    "⚠️ = RSI 70 이상(단기 과열 가능)."
                )

                st.markdown("#### 📊 추천 종목 차트 보기")
                pick = st.selectbox(
                    "종목 선택",
                    [f"{n} ({t})" for n, t in zip(f["종목"], f["티커"])],
                    key="reco_pick",
                )
                p_tk = pick.rsplit("(", 1)[1].rstrip(")")
                p_name = pick.rsplit(" (", 1)[0]
                pdf = load(p_tk, "5y")
                if len(pdf) >= 130:
                    pdf = add_indicators(pdf)
                    p_per, p_pbr, _ = get_fundamentals(p_tk)
                    m1, m2, m3 = st.columns(3)
                    m1.metric("현재가", fmt_price(pdf["Close"].iloc[-1], p_tk), fmt_pct(pct_change(pdf, 1)))
                    m2.metric("PER", fmt_ratio(p_per))
                    m3.metric("PBR", fmt_ratio(p_pbr))
                    st.plotly_chart(
                        price_chart(
                            pdf,
                            f"{p_name} 주가 추세 (1년)",
                            days=250,
                            regimes=build_regimes(pdf),
                        ),
                        use_container_width=True,
                        key="reco_chart",
                    )
    else:
        st.info("조건을 고른 뒤 **‘상승장 종목 찾기’** 버튼을 눌러 주세요.")

    st.warning(
        "⚠️ 이동평균·모멘텀 기반의 기계적 스크리닝 결과일 뿐 매수 추천이 아닙니다. "
        "이미 많이 오른 종목은 조정을 받을 수 있으니 재무·뉴스 등을 함께 확인하세요."
    )

st.divider()
st.caption(
    "⚠️ 본 앱의 결과는 과거 가격 기반의 기술적 분석이며 미래 수익을 보장하지 않습니다. "
    "투자 판단과 책임은 본인에게 있습니다."
)
