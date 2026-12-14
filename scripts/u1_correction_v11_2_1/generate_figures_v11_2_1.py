"""U1 v11.2.1 — bilingual figures with CORRECTED CVaR direction interpretation.
HIGHER J = BETTER tail resilience. Δ>0 → cfg_a has BETTER tail resilience than cfg_b.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CFG_ORDER = ["C1","C3-greedy","G3","L3"]
CFG_COLORS = {"C1":"#406da3","C3-greedy":"#e29945","G3":"#6a9f78","L3":"#b24a36"}

L = {
    "f1_title": {"uk":"Γ (ефект просторового режиму) — U1 v11.2.1","en":"Γ (spatial regime effect) — U1 v11.2.1"},
    "f1_x":     {"uk":"Γ = Δ(D-spatial) − Δ(D-random), одиниці ρ","en":"Γ = Δ(D-spatial) − Δ(D-random), units of ρ"},
    "f1_caption":{"uk":"Негативне Γ = зменшення хвостової переваги G3 (або C3-greedy) над L3 у просторовому режимі","en":"Negative Γ = reduced tail advantage of G3 (or C3-greedy) over L3 in the spatial regime"},
    "f2_title": {"uk":"(T+1)·Γ — накопичена втрата хвостової переваги (N=160)","en":"(T+1)·Γ — cumulative upper-tail loss (N=160)"},
    "f2_y":     {"uk":"(T+1)·Γ (одиниці L_T)","en":"(T+1)·Γ (units of L_T)"},
    "f3_title": {"uk":"Δ за режимами (T=100); Δ>0 означає кращу хвостову стійкість cfg_a","en":"Δ by regime (T=100); Δ>0 means cfg_a has better tail resilience"},
    "f3_y":     {"uk":"Δ = J(cfg_a) − J(cfg_b)","en":"Δ = J(cfg_a) − J(cfg_b)"},
    "f4_title": {"uk":"J = нижньохвостовий CVaR₀.₁₀(ρ) — вище значення = краща хвостова стійкість","en":"J = lower-tail CVaR₀.₁₀(ρ) — higher value = better tail resilience"},
    "f4_y":     {"uk":"J (нижньохвостовий CVaR₀.₁₀)","en":"J (lower-tail CVaR₀.₁₀)"},
    "f5_title": {"uk":"S_A = J(A, D-spatial) − J(A, D-random); S_A<0 = гірше у spatial","en":"S_A = J(A, D-spatial) − J(A, D-random); S_A<0 = worse in spatial"},
    "f5_y":     {"uk":"S_A","en":"S_A"},
    "f6_title": {"uk":"Ω = Γ(N=160) − Γ(N=80)","en":"Ω = Γ(N=160) − Γ(N=80)"},
    "f6_y":     {"uk":"Ω","en":"Ω"},
    "arch":     {"uk":"Архітектура","en":"Architecture"},
    "horizon":  {"uk":"Горизонт T","en":"Horizon T"},
    "N_label":  {"uk":"N=","en":"N="},
    "version":  {"uk":"v11.2.1","en":"v11.2.1"},
}

def savefig(fig, base, lang):
    for ext in ("png","pdf"):
        fig.savefig(f"{base}_{lang}.{ext}", dpi=240, bbox_inches="tight")
    plt.close(fig)

def fig1_gamma_forest(gamma_df, out, lang):
    N_order=[160,80]; T_order=[100,20,10,5]
    rows=[]
    for N in N_order:
        for T in T_order:
            for k in ["Gamma_4","Gamma_5"]:
                r = gamma_df[(gamma_df.contrast==k)&(gamma_df.N==N)&(gamma_df.horizon_T==T)].iloc[0]
                rows.append((N,T,k,r.gamma_obs,r.ci_lower_95,r.ci_upper_95))
    fig,ax=plt.subplots(figsize=(8,6))
    for i,(N,T,k,pt,lo,hi) in enumerate(rows):
        color="#245c91" if k=="Gamma_4" else "#b24a36"
        ax.errorbar(pt,i,xerr=[[pt-lo],[hi-pt]],fmt="o",color=color,markersize=6,capsize=4)
    ax.axvline(0,color="0.3",lw=0.8)
    ax.set_yticks(np.arange(len(rows)))
    ax.set_yticklabels([f"N={N} T={T} {('Γ₄' if k=='Gamma_4' else 'Γ₅')}" for N,T,k,*_ in rows], fontsize=8)
    ax.set_xlabel(L["f1_x"][lang])
    ax.set_title(L["f1_title"][lang], fontsize=10)
    ax.grid(axis="x",alpha=0.25)
    import matplotlib.patches as mpatches
    h1=mpatches.Patch(color="#245c91",label="Γ₄ (G3 vs L3)"); h2=mpatches.Patch(color="#b24a36",label="Γ₅ (C3-greedy vs L3)")
    ax.legend(handles=[h1,h2], loc="lower right", frameon=False, fontsize=8)
    fig.text(0.5,-0.02,L["f1_caption"][lang], ha="center", fontsize=7, style="italic")
    fig.tight_layout()
    savefig(fig,str(out/"U1_fig1_gamma_forest_v11_2_1"),lang)

def fig2_uppertail(ut_df, out, lang):
    sub = ut_df[ut_df.N==160].sort_values("horizon_T")
    fig,ax=plt.subplots(figsize=(7,4))
    for k,color,name in [("Gamma_4","#245c91","Γ₄"),("Gamma_5","#b24a36","Γ₅")]:
        s = sub[sub.contrast==k].sort_values("horizon_T")
        ax.errorbar(s["horizon_T"], s["Tp1_times_gamma"],
                    yerr=[s["Tp1_times_gamma"]-s["Tp1_ci_lower"], s["Tp1_ci_upper"]-s["Tp1_times_gamma"]],
                    fmt="o-",color=color,markersize=5,capsize=4,label=name)
    ax.axhline(0,color="0.3",lw=0.7)
    ax.set_xlabel(L["horizon"][lang]); ax.set_ylabel(L["f2_y"][lang])
    ax.set_title(L["f2_title"][lang] + f" — {L['version'][lang]}", fontsize=10)
    ax.legend(frameon=False); ax.grid(alpha=0.25)
    fig.tight_layout()
    savefig(fig,str(out/"U1_fig2_uppertail_cumloss_v11_2_1"),lang)

def fig3_delta_by_regime(delta_df, out, lang):
    fig,axes=plt.subplots(1,2,figsize=(10,4),sharey=True)
    for ax,N in zip(axes,[80,160]):
        pts=[]
        for k,color in [("Delta_4","#245c91"),("Delta_5","#b24a36"),("Delta_overall","#6a9f78")]:
            for reg,marker in [("D_random","o"),("D_spatial","s")]:
                r = delta_df[(delta_df.contrast==k)&(delta_df.N==N)&(delta_df.horizon_T==100)&(delta_df.regime==reg)].iloc[0]
                pts.append((f"{k}·{reg[2:]}", r.delta_obs, color, marker))
        for i,(lbl,v,color,marker) in enumerate(pts):
            ax.plot(i,v,marker=marker,color=color,markersize=8)
        ax.axhline(0,color="0.3",lw=0.7)
        ax.set_xticks(range(len(pts))); ax.set_xticklabels([p[0] for p in pts], rotation=35, ha="right", fontsize=7)
        ax.set_title(f"{L['N_label'][lang]}{N}")
        ax.grid(axis="y",alpha=0.25)
    axes[0].set_ylabel(L["f3_y"][lang])
    fig.suptitle(L["f3_title"][lang] + f" — {L['version'][lang]}", fontsize=10, y=1.02)
    fig.tight_layout()
    savefig(fig,str(out/"U1_fig3_delta_by_regime_v11_2_1"),lang)

def fig4_descriptive(desc_df, out, lang):
    fig,axes=plt.subplots(1,2,figsize=(10,4),sharey=True)
    width=0.35
    for ax,N in zip(axes,[80,160]):
        s=desc_df[desc_df.N==N]
        x=np.arange(len(CFG_ORDER))
        for i,reg in enumerate(["D_random","D_spatial"]):
            vals=[s[(s.config==cfg)&(s.regime==reg)]["rho_CVaR_conditional"].iloc[0] for cfg in CFG_ORDER]
            ax.bar(x+(i-0.5)*width, vals, width, label=reg, color=["#4b6b8c","#c47f3a"][i], alpha=0.85)
        ax.set_xticks(x); ax.set_xticklabels(CFG_ORDER)
        ax.set_title(f"{L['N_label'][lang]}{N}")
        ax.grid(axis="y",alpha=0.25)
        if N==80: ax.legend(frameon=False, fontsize=8)
        ax.set_xlabel(L["arch"][lang])
    axes[0].set_ylabel(L["f4_y"][lang])
    fig.suptitle(L["f4_title"][lang] + f" — {L['version'][lang]}", fontsize=10, y=1.02)
    fig.tight_layout()
    savefig(fig,str(out/"U1_fig4_descriptive_v11_2_1"),lang)

def fig5_S_per_arch(sA_df, out, lang):
    fig,axes=plt.subplots(1,2,figsize=(10,4),sharey=True)
    Tv=[5,10,20,100]
    for ax,N in zip(axes,[80,160]):
        for cfg in CFG_ORDER:
            s=sA_df[(sA_df.N==N)&(sA_df.config==cfg)].sort_values("horizon_T")
            ax.errorbar(s["horizon_T"], s["s_obs"], yerr=[s["s_obs"]-s["ci_lower_95"], s["ci_upper_95"]-s["s_obs"]],
                        fmt="o-", markersize=5, capsize=3, label=cfg, color=CFG_COLORS[cfg])
        ax.axhline(0,color="0.3",lw=0.7); ax.set_xscale("log"); ax.set_xticks(Tv); ax.set_xticklabels(Tv)
        ax.set_xlabel(L["horizon"][lang]); ax.set_title(f"{L['N_label'][lang]}{N}")
        ax.grid(alpha=0.25)
        if N==80: ax.legend(frameon=False, fontsize=8)
    axes[0].set_ylabel(L["f5_y"][lang])
    fig.suptitle(L["f5_title"][lang] + f" — {L['version'][lang]}", fontsize=10, y=1.02)
    fig.tight_layout()
    savefig(fig,str(out/"U1_fig5_S_per_arch_v11_2_1"),lang)

def fig6_omega(om_df, out, lang):
    fig,ax=plt.subplots(figsize=(7,4))
    Tv=[5,10,20,100]
    for k,color,nm in [("Gamma_4","#245c91","Ω₄"),("Gamma_5","#b24a36","Ω₅")]:
        s=om_df[om_df.contrast==k].sort_values("horizon_T")
        ax.errorbar(s["horizon_T"], s["omega_obs"], yerr=[s["omega_obs"]-s["ci_lower_95"], s["ci_upper_95"]-s["omega_obs"]],
                    fmt="o-", markersize=5, capsize=4, label=nm, color=color)
    ax.axhline(0,color="0.3",lw=0.7); ax.set_xscale("log"); ax.set_xticks(Tv); ax.set_xticklabels(Tv)
    ax.set_xlabel(L["horizon"][lang]); ax.set_ylabel(L["f6_y"][lang])
    ax.set_title(L["f6_title"][lang] + f" — {L['version'][lang]}", fontsize=10)
    ax.legend(frameon=False); ax.grid(alpha=0.25)
    fig.tight_layout()
    savefig(fig,str(out/"U1_fig6_omega_v11_2_1"),lang)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--agg",default="U1_correction_v11_2_1/aggregated")
    p.add_argument("--out",default="U1_correction_v11_2_1/figures")
    p.add_argument("--lang",choices=["uk","en","both"],default="both")
    a=p.parse_args()
    agg=Path(a.agg); out=Path(a.out); out.mkdir(parents=True, exist_ok=True)
    g=pd.read_csv(agg/"U1_Gamma_contrasts_v11_2_1.csv")
    d=pd.read_csv(agg/"U1_Delta_per_regime_v11_2_1.csv")
    sA=pd.read_csv(agg/"U1_S_per_arch_v11_2_1.csv")
    om=pd.read_csv(agg/"U1_Omega_cross_cell_v11_2_1.csv")
    ut=pd.read_csv(agg/"U1_uppertail_cumloss_Gamma_v11_2_1.csv")
    desc=pd.read_csv(agg/"U1_descriptive_statistics_v11_2_1.csv")
    langs=["uk","en"] if a.lang=="both" else [a.lang]
    for lang in langs:
        print(f"[fig] {lang}")
        fig1_gamma_forest(g,out,lang)
        fig2_uppertail(ut,out,lang)
        fig3_delta_by_regime(d,out,lang)
        fig4_descriptive(desc,out,lang)
        fig5_S_per_arch(sA,out,lang)
        fig6_omega(om,out,lang)
    print("DONE")

if __name__=="__main__": main()
