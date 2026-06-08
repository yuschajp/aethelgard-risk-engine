import pandas as pd
import numpy as np
from datetime import datetime

class UnifiedSecurityMaster:
    def __init__(self):
        self.security_registry = {}

    def register_security(self, security_id, asset_class, symbol, issuer, name, custom_attributes):
        self.security_registry[security_id] = {
            "asset_class": asset_class,
            "symbol": symbol,
            "issuer": issuer,
            "name": name,
            "attributes": custom_attributes
        }

    def get_security(self, security_id):
        return self.security_registry.get(security_id, None)


class PortfolioLedgerState:
    def __init__(self, security_master):
        self.security_master = security_master
        self.positions = []

    def load_position(self, account_id, security_id, current_notional, cost_basis):
        security_info = self.security_master.get_security(security_id)
        if not security_info:
            return False
        
        self.positions.append({
            "account_id": account_id,
            "security_id": security_id,
            "asset_class": security_info["asset_class"],
            "symbol": security_info["symbol"],
            "issuer": security_info["issuer"],
            "notional": float(current_notional),
            "cost_basis": float(cost_basis),
            "attributes": security_info["attributes"]
        })
        return True

    def to_dataframe(self):
        return pd.DataFrame(self.positions)


class FixedIncomeAnalyticsEngine:
    @staticmethod
    def calculate_bond_metrics(notional, coupon_rate, years_to_maturity, market_yield, frequency=2):
        total_periods = int(years_to_maturity * frequency)
        coupon_payment = (coupon_rate * notional) / frequency
        rate_per_period = market_yield / frequency

        periods = np.arange(1, total_periods + 1)
        cash_flows = np.full(total_periods, coupon_payment)
        cash_flows[-1] += notional

        discount_factors = (1 + rate_per_period) ** periods
        pv_cash_flows = cash_flows / discount_factors
        bond_pv = np.sum(pv_cash_flows)

        time_weighted_pv = pv_cash_flows * (periods / frequency)
        macaulay_duration = np.sum(time_weighted_pv) / bond_pv
        modified_duration = macaulay_duration / (1 + (market_yield / frequency))

        return bond_pv, modified_duration

    def execute_curve_shock(self, ledger_df, base_yield=0.0450, shock_bps=1):
        shock_pct = shock_bps / 10000
        shocked_yield = base_yield + shock_pct

        total_base_value = 0.0
        total_shocked_value = 0.0
        weighted_duration_sum = 0.0

        print(f"\n[RISK RUN] Simulating systemic parallel yield curve shift (+{shock_bps} bps)...")
        print("-" * 95)

        for idx, row in ledger_df.iterrows():
            if row["asset_class"] != "Fixed_Income":
                total_base_value += row["notional"]
                total_shocked_value += row["notional"]
                continue

            attrs = row["attributes"]
            years_to_mat = 20.0 if row["symbol"] == "US037833AK68" else 5.0 

            base_pv, mod_dur = self.calculate_bond_metrics(
                row["notional"], attrs["coupon_rate"], years_to_mat, base_yield, attrs["payment_frequency"]
            )
            shocked_pv, _ = self.calculate_bond_metrics(
                row["notional"], attrs["coupon_rate"], years_to_mat, shocked_yield, attrs["payment_frequency"]
            )

            total_base_value += base_pv
            total_shocked_value += shocked_pv
            weighted_duration_sum += mod_dur * base_pv

            print(f"Asset: {row['symbol']:<12} | Base PV: ${base_pv:,.2f} | Shocked PV: ${shocked_pv:,.2f} | Mod Duration: {mod_dur:.2f} Yrs")

        portfolio_dv01 = total_shocked_value - total_base_value
        avg_portfolio_duration = weighted_duration_sum / total_base_value if total_base_value > 0 else 0

        return avg_portfolio_duration, portfolio_dv01


class PreTradeComplianceGateway:
    """
    Deterministic Compliance State Machine modeled after Aladdin's core gatekeeper.
    Evaluates proposed trades against active fund concentration and rating parameters.
    """
    def __init__(self, max_issuer_concentration=0.25):
        self.max_issuer_concentration = max_issuer_concentration

    def evaluate_order(self, ledger_df, target_security_id, target_notional, sec_master):
        """
        Intercepts proposed trades and validates compliance limits before execution routing.
        """
        print("\n" + "="*95)
        print("                     PRE-TRADE MANDATE COMPLIANCE VALIDATION LOOP")
        print("="*95)
        
        security_info = sec_master.get_security(target_security_id)
        if not security_info:
            print(f"[REJECTED] Compliance check failed: Order security {target_security_id} unknown.")
            return False

        issuer = security_info["issuer"]
        symbol = security_info["symbol"]
        current_portfolio_nav = ledger_df["notional"].sum()
        projected_portfolio_nav = current_portfolio_nav + target_notional

        print(f"Evaluating Proposed Order: [BUY | {security_info['asset_class']} | {symbol} | Proposed Notional: ${target_notional:,.2f}]")
        print("-" * 95)

        # 1. Rule Check: Credit Rating Validation
        if security_info["asset_class"] == "Fixed_Income":
            rating = security_info["attributes"].get("credit_rating", "NR")
            print(f"[CHECK] Evaluating Issuer Credit Rating: {rating}...")
            if rating in ["B+", "B", "B-", "CCC", "D"]: # Simple logic identifying speculative-grade blocks
                print(f"[BREACH] CRITICAL COMPLIANCE VIOLATION: Credit Rating '{rating}' breaches firm risk limits.")
                print("[RESULT] TRANSACTION SYSTEMATICALLY BLOCKED BY RISK CONTROL GATEWAY. Status: REJECTED.")
                return False
            print("[PASSED] Credit Rating check within compliance limits.")

        # 2. Rule Check: Concentration Matrix Validation
        # Sum current exposure to this specific parent issuer across all asset classes (Equities + Bonds combined)
        current_issuer_exposure = ledger_df[ledger_df["issuer"] == issuer]["notional"].sum()
        projected_issuer_exposure = current_issuer_exposure + target_notional
        projected_concentration_pct = projected_issuer_exposure / projected_portfolio_nav

        print(f"[CHECK] Evaluating Parent Issuer Concentration Limit (Max: {self.max_issuer_concentration*100:.1f}%)...")
        print(f"  Current {issuer} Exposure   : ${current_issuer_exposure:,.2f}")
        print(f"  Projected {issuer} Exposure : ${projected_issuer_exposure:,.2f} ({projected_concentration_pct*100:.2f}% of projected NAV)")

        if projected_concentration_pct > self.max_issuer_concentration:
            print(f"[BREACH] CRITICAL COMPLIANCE VIOLATION:")
            print(f"  --> Rule ID: RULE_CONC_MAX_25 | Limit: {self.max_issuer_concentration*100:.2f}% Max | Projected: {projected_concentration_pct*100:.2f}%")
            print("[RESULT] TRANSACTION SYSTEMATICALLY BLOCKED BY RISK CONTROL GATEWAY. Status: REJECTED.")
            return False

        print(f"[PASSED] Issuer concentration check within compliance limits.")
        print("[RESULT] ORDER PASSED COMPLIANCE SCORECARD. Status: ROUTED_FOR_EXECUTION.")
        return True


# ==========================================
# RUNTIME RISK & COMPLIANCE ENSEMBLE
# ==========================================
if __name__ == "__main__":
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Initializing Aethelgard Enterprise Portfolio Engine...")
    
    sec_master = UnifiedSecurityMaster()
    sec_master.register_security(
        "SEC_EQ_001", "Equity", "AAPL", "Apple Inc.", "Apple Inc. Stock", {"beta": 1.15}
    )
    sec_master.register_security(
        "SEC_FI_789", "Fixed_Income", "US037833AK68", "Apple Inc.", "Apple Corp Bond 3.85%", {"coupon_rate": 0.0385, "payment_frequency": 2, "credit_rating": "AA-"}
    )
    sec_master.register_security(
        "SEC_FI_112", "Fixed_Income", "US91282CHC82", "US Government", "US Treasury Note 4.25%", {"coupon_rate": 0.0425, "payment_frequency": 2, "credit_rating": "AAA"}
    )

    ledger = PortfolioLedgerState(sec_master)
    ledger.load_position("FUND_ALPHA_NY", "SEC_EQ_001", 35000000, 31000000)
    ledger.load_position("FUND_ALPHA_NY", "SEC_FI_789", 50000000, 49500000)
    ledger.load_position("FUND_OMEGA_GLBL", "SEC_FI_112", 115000000, 115000000)
    
    df = ledger.to_dataframe()
    
    # Run the Quantitative Risk Analytics Suite
    risk_desk = FixedIncomeAnalyticsEngine()
    duration, dv01 = risk_desk.execute_curve_shock(df, base_yield=0.0450, shock_bps=1)

    print("\n" + "="*95)
    print("                          QUANTITATIVE RISK ACCORDION")
    print("="*95)
    print(f"Total Portfolio Blended Asset Valuation : ${df['notional'].sum():,.2f}")
    print(f"Fixed-Income Segment Weighted Duration  : {duration:.2f} Years")
    print(f"Systemic Interest Rate Sensitivity DV01 : ${dv01:,.2f}  (Exposure per +1 bps curve shift)")
    print("="*95)

    # Fire up the Pre-Trade Compliance Gateway Machine
    compliance_gateway = PreTradeComplianceGateway(max_issuer_concentration=0.25)
    
    # Simulate a massive block order purchase of more Apple Corporate Bonds that would violate our 25% issuer ceiling
    proposed_order_notional = 25000000 
    compliance_gateway.evaluate_order(df, "SEC_FI_789", proposed_order_notional, sec_master)
    print("="*95 + "\n")
