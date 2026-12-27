import numpy as np
from scipy.stats import norm


def calc_newsvendor(
    price: float,
    cost: float,
    salvage_value: float,
    mean_demand: float,
    std_demand: float,
    stock_on_hand: float = 0.0,
) -> dict:
    """Расчёт оптимального заказа (Newsvendor), точки безубыточности и рисков."""
    cu = max(price - cost, 0.01)  # недополученная прибыль при нехватке
    co = max(cost - salvage_value, 0.01)  # убыток от остатка/списания

    critical_ratio = cu / (cu + co)
    sigma = max(std_demand, 1e-6)
    optimal_total_stock = float(norm.ppf(critical_ratio, loc=mean_demand, scale=sigma))
    optimal_order = max(0.0, optimal_total_stock - stock_on_hand)

    break_even_units = cost / max(price - salvage_value, 1e-6) if price > salvage_value else np.inf
    waste_risk_pct = float((1.0 - critical_ratio) * 100.0)

    return {
        "critical_ratio": critical_ratio,
        "optimal_total_stock": optimal_total_stock,
        "optimal_order": optimal_order,
        "break_even_units": break_even_units,
        "waste_risk_pct": waste_risk_pct,
    }


def simulate_scenarios(
    order_qty: float,
    price: float,
    cost: float,
    salvage_value: float,
    mean_demand: float,
    std_demand: float,
    n_sim: int = 2000,
    seed: int = 42,
) -> dict:
    """Монте-Карло для оценки прибыли и списаний по сценариям."""
    rng = np.random.default_rng(seed)
    demands = np.maximum(0.0, rng.normal(mean_demand, max(std_demand, 1e-6), size=n_sim))

    sold = np.minimum(order_qty, demands)
    leftover = np.maximum(0.0, order_qty - demands)
    profits = sold * price + leftover * salvage_value - order_qty * cost

    return {
        "mean_profit": float(np.mean(profits)),
        "p10_profit": float(np.percentile(profits, 10)),
        "p50_profit": float(np.percentile(profits, 50)),
        "p90_profit": float(np.percentile(profits, 90)),
        "mean_leftover": float(np.mean(leftover)),
        "profits": profits,
    }