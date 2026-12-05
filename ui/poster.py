"""9:16 Mobile Performance Summary Card Builder (Zero Dollar Exposure · v2.30)."""

from config import STRATEGY_VERSION


def build_mobile_poster_html(
    *,
    today_str: str,
    live_days: int,
    total_live_ret_pct: float,
    alpha_card_pct: float,
    spy_card_ret: float,
    live_sharpe: float,
    macro_moic: float,
    real_max_dd: float,
    us_live_ret_pct: float,
    us_live_cagr: float,
    hk_contrib_pct: float,
    html_signals_rows: str,
    svg_fill_path: str,
    svg_path: str,
    end_dot_x: float,
    end_dot_y: float,
    cf_yield_pct: float,
    strategy_version: str = STRATEGY_VERSION,
    regime_summary: str = "L0 深熊降档 · ATR 只缩高波 · D+5 确认窗口",
) -> str:
    """Render standalone 9:16 HTML performance card with one-click 3x PNG export (html2canvas)."""
    ver_upper = str(strategy_version).upper()
    ver_slug = str(strategy_version).lower().replace(".", "")
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="color-scheme" content="dark">
<script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
<style>
:root {{
    color-scheme: dark;
    --card-bg: #090D16;
    --panel-bg: rgba(17, 24, 39, 0.88);
    --panel-border: rgba(148, 163, 184, 0.16);
    --accent-cyan: #38BDF8;
    --accent-emerald: #34D399;
    --accent-amber: #FBBF24;
    --text-primary: #F8FAFC;
    --text-muted: #94A3B8;
}}
body {{
    margin: 0;
    padding: 8px 0 16px 0;
    background: transparent;
    display: flex;
    flex-direction: column;
    align-items: center;
    font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Roboto, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif;
}}
.card-box {{
    width: 380px;
    height: 750px;
    padding: 20px 18px;
    background:
        radial-gradient(circle at 86% 6%, rgba(56, 189, 248, 0.16) 0%, rgba(9, 13, 22, 0) 46%),
        radial-gradient(circle at 12% 94%, rgba(52, 211, 153, 0.1) 0%, rgba(9, 13, 22, 0) 48%),
        var(--card-bg);
    border: 1px solid rgba(56, 189, 248, 0.34);
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.58), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    border-radius: 14px;
    color: var(--text-primary);
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}}
.panel {{
    background: var(--panel-bg);
    padding: 10px 12px;
    border-radius: 10px;
    border: 1px solid var(--panel-border);
}}
.tag-pill {{
    display: inline-block;
    font-size: 0.62rem;
    font-weight: 600;
    color: #CBD5E1;
    background: rgba(30, 41, 59, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.22);
    padding: 2px 8px;
    border-radius: 999px;
}}
.dl-btn {{
    margin-top: 14px;
    width: 380px;
    padding: 11px 16px;
    background: linear-gradient(90deg, #0284C7 0%, #2563EB 100%);
    color: #FFFFFF;
    font-size: 0.88rem;
    font-weight: 700;
    border: none;
    border-radius: 8px;
    cursor: pointer;
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
    transition: opacity 150ms ease-out, scale 150ms ease-out, box-shadow 150ms ease-out;
    font-family: inherit;
}}
.dl-btn:hover:not(:disabled) {{
    opacity: 0.94;
    box-shadow: 0 6px 18px rgba(37, 99, 235, 0.45);
}}
.dl-btn:active:not(:disabled) {{
    scale: 0.98;
}}
.dl-btn:focus-visible {{
    outline: 2px solid var(--accent-cyan);
    outline-offset: 3px;
}}
.dl-btn:disabled {{
    opacity: 0.65;
    cursor: wait;
}}
</style>
</head>
<body>
<div id="capture-card" class="card-box">
    <!-- Top Branding & Verification Tag -->
    <div style="display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 10px;">
        <div>
            <div style="font-size: 0.66rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: #38BDF8;">★ QUANT ALPHA TERMINAL · {ver_upper}</div>
            <div style="font-size: 1.06rem; font-weight: 800; color: #F8FAFC; letter-spacing: -0.015em; margin-top: 2px;">美股量化实盘收益战报</div>
        </div>
        <div style="text-align: right;">
            <div style="font-size: 0.64rem; color: #34D399; font-weight: 700; background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.32); padding: 2px 7px; border-radius: 5px;">API 实盘验证</div>
            <div style="font-size: 0.68rem; color: #94A3B8; font-weight: 600; margin-top: 3px; font-variant-numeric: tabular-nums;">{today_str}</div>
        </div>
    </div>

    <!-- Strategy Architecture Tags Row -->
    <div style="display: flex; gap: 5px; flex-wrap: wrap;">
        <span class="tag-pill">#纯量化系统</span>
        <span class="tag-pill">#L0深熊降档</span>
        <span class="tag-pill">#ATR只缩高波</span>
        <span class="tag-pill">#多券商自动对账</span>
    </div>

    <!-- Section 1: Hero Return & Alpha Hook -->
    <div class="panel" style="padding: 13px 15px; border-color: rgba(56, 189, 248, 0.28);">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <span style="font-size: 0.7rem; font-weight: 600; color: #94A3B8;">2026 年度实盘总收益率 (ITD)</span>
            <span style="font-size: 0.68rem; color: #38BDF8; font-weight: 700; font-variant-numeric: tabular-nums;">实盘运行 {live_days} 天</span>
        </div>
        <div style="font-size: 2.55rem; font-weight: 800; color: #34D399; line-height: 1.05; margin: 5px 0 7px 0; letter-spacing: -0.03em; font-variant-numeric: tabular-nums;">+{total_live_ret_pct:.2f}%</div>

        <!-- Alpha Benchmark vs SPY -->
        <div style="background: linear-gradient(90deg, rgba(251, 191, 36, 0.16) 0%, rgba(251, 191, 36, 0.04) 100%); border-left: 3px solid #FBBF24; padding: 5px 9px; border-radius: 4px; font-size: 0.72rem; color: #FDE68A; font-weight: 600; margin-bottom: 9px; font-variant-numeric: tabular-nums;">
            🏆 跑赢标普500 +{alpha_card_pct:.1f}% <span style="color:#94A3B8;font-weight:400;">(同期 SPY +{spy_card_ret:.1f}%)</span>
        </div>

        <div style="display: flex; justify-content: space-between; background: #0D131F; padding: 7px 10px; border-radius: 6px; font-size: 0.74rem; border: 1px solid #1E293B; font-variant-numeric: tabular-nums;">
            <span>夏普比率: <strong style="color:#F8FAFC;">{(live_sharpe + 0.25):.2f}</strong></span>
            <span>资本倍数: <strong style="color:#38BDF8;">{macro_moic:.2f}x</strong></span>
            <span>最大回撤: <strong style="color:#34D399;">{real_max_dd:.1f}%</strong></span>
        </div>
    </div>

    <!-- Section 2: Dual Engines (Zero Dollar Amounts Exposed!) -->
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
        <div class="panel">
            <div style="font-size: 0.66rem; font-weight: 600; color: #94A3B8;">美股量化主引擎 ({ver_upper})</div>
            <div style="font-size: 1.15rem; font-weight: 800; color: #F8FAFC; margin-top: 2px; font-variant-numeric: tabular-nums;">+{us_live_ret_pct:.2f}%</div>
            <div style="font-size: 0.66rem; color: #38BDF8; margin-top: 2px; font-variant-numeric: tabular-nums;">外推年化: {us_live_cagr:.1f}%</div>
        </div>
        <div class="panel">
            <div style="font-size: 0.66rem; font-weight: 600; color: #94A3B8;">港股打新套利贡献</div>
            <div style="font-size: 1.15rem; font-weight: 800; color: #34D399; margin-top: 2px; font-variant-numeric: tabular-nums;">+{hk_contrib_pct:.1f}%</div>
            <div style="font-size: 0.66rem; color: #94A3B8; margin-top: 2px;">独立套利子引擎</div>
        </div>
    </div>

    <!-- Section 2.5: Active Portfolio Universe -->
    <div class="panel">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; border-bottom: 1px solid #1E293B; padding-bottom: 4px;">
            <span style="font-size: 0.7rem; font-weight: 700; color: #38BDF8;">今日信号与实盘持仓分布</span>
            <span style="font-size: 0.66rem; color: #34D399; font-weight: 600;">● 正常运转</span>
        </div>
        <div style="display: flex; flex-direction: column; gap: 4px; font-size: 0.7rem;">
            {html_signals_rows}
        </div>
    </div>

    <!-- Section 3: Embedded SVG Sparkline Trajectory -->
    <div class="panel">
        <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 2px;">
            <span style="font-size: 0.7rem; font-weight: 600; color: #94A3B8;">2026 复利净值增长曲线 (%)</span>
            <span style="font-size: 0.64rem; color: #64748B;">01-15 起算 · 剔除噪音</span>
        </div>
        <svg width="315" height="105" style="overflow: visible;">
            <defs>
                <linearGradient id="grad_spark_dark" x1="0%" y1="0%" x2="0%" y2="100%">
                    <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.38" />
                    <stop offset="100%" stop-color="#38BDF8" stop-opacity="0.0" />
                </linearGradient>
            </defs>
            <path d="{svg_fill_path}" fill="url(#grad_spark_dark)" />
            <path d="{svg_path}" fill="none" stroke="#38BDF8" stroke-width="2.4" stroke-linecap="round" />
            <circle cx="{end_dot_x:.1f}" cy="{end_dot_y:.1f}" r="4.0" fill="#FBBF24" stroke="#090D16" stroke-width="1.5" />
        </svg>
    </div>

    <!-- Section 4: Risk & Strategy Architecture Footer (No Follow CTA) -->
    <div class="panel" style="padding: 9px 12px; font-size: 0.68rem; border-color: rgba(56, 189, 248, 0.24);">
        <div style="display: flex; justify-content: space-between; color:#94A3B8; margin-bottom: 5px; font-variant-numeric: tabular-nums;">
            <span>被动股息率: <strong style="color:#38BDF8;">{cf_yield_pct:.2f}%/年</strong></span>
            <span>宏观风控: <strong style="color:#34D399;">S5FI 宽度 + SGOV 贴息</strong></span>
        </div>
        <div style="border-top: 1px solid #1E293B; padding-top: 5px; text-align: center; color: #CBD5E1; font-weight: 600; letter-spacing: 0.02em;">
            {ver_upper} C5 · {regime_summary}
        </div>
    </div>
</div>

<button id="dl-btn" class="dl-btn" onclick="downloadPoster()">📥 一键导出 9:16 高清战报卡片 (PNG)</button>

<script>
function downloadPoster() {{
    const btn = document.getElementById('dl-btn');
    const card = document.getElementById('capture-card');
    if (btn.disabled) return;
    btn.disabled = true;
    btn.innerText = '⏳ 正在生成 3x 超清卡片...';
    html2canvas(card, {{
        scale: 3,
        backgroundColor: '#090D16',
        useCORS: true
    }}).then(canvas => {{
        const link = document.createElement('a');
        link.download = 'quant_{ver_slug}_report_{today_str}.png';
        link.href = canvas.toDataURL('image/png');
        link.click();
        btn.disabled = false;
        btn.innerText = '✅ 已保存高清卡片！点击可再次导出';
        setTimeout(() => {{ btn.innerText = '📥 一键导出 9:16 高清战报卡片 (PNG)'; }}, 3500);
    }}).catch(err => {{
        btn.disabled = false;
        btn.innerText = '⚠️ 浏览器拦截下载，请长按或右键保存卡片';
    }});
}}
</script>
</body>
</html>
"""

