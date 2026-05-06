from mingli_customer.aggregate import DISAGREEMENT_NOTE, aggregate_readings
from mingli_customer.schemas import CustomerReading


def make_reading(summary: str):
    domain = {
        "summary": "中性",
        "evidence": [{"point": "日主庚", "source": "day"}],
        "confidence_0_to_100": 60,
    }
    payload = {
        "summary": summary,
        "day_master_assessment": domain,
        "structure_assessment": domain,
        "career": domain,
        "wealth": domain,
        "relationship": domain,
        "health": domain,
        "timing": [
            {
                "period": "未来1年",
                "signal": "信息不足",
                "evidence": [{"point": "仅四柱", "source": "month"}],
                "advice": "保守",
                "confidence_0_to_100": 40,
            }
        ],
        "risks": [{"risk": "偏差", "why": "信息不足", "mitigation": "复核"}],
        "actions": [{"action": "复盘", "reason": "稳健", "time_horizon": "3个月"}],
        "uncertainty": ["缺少大运流年"],
        "confidence": {"overall_0_to_100": 70},
    }
    return CustomerReading.model_validate(payload) if hasattr(CustomerReading, "model_validate") else CustomerReading.parse_obj(payload)


def test_single_reading_returns_same():
    r = make_reading("A")
    out = aggregate_readings([r])
    assert out.summary == "A"


def test_multiple_readings_returns_valid_customer_reading():
    r1 = make_reading("A")
    r2 = make_reading("B")
    out = aggregate_readings([r1, r2])
    assert isinstance(out, CustomerReading)


def test_multiple_readings_adds_uncertainty_note():
    r1 = make_reading("A")
    r2 = make_reading("B")
    out = aggregate_readings([r1, r2])
    assert DISAGREEMENT_NOTE in out.uncertainty
