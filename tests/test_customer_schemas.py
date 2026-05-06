import pytest
from pydantic import ValidationError

from mingli_customer.schemas import CustomerInput, CustomerReading


def valid_input():
    return {
        "birth_info": {"name": "示例客户", "gender": "男"},
        "bazi": {
            "four_pillars": {
                "year": {"stem": "癸", "branch": "酉"},
                "month": {"stem": "丙", "branch": "辰"},
                "day": {"stem": "庚", "branch": "申"},
                "hour": {"stem": "丙", "branch": "子"},
            },
            "day_master": "庚金",
        },
    }


def valid_luck_cycles():
    return [
        {
            "index": 1,
            "pillar": {"stem": "丁", "branch": "巳"},
            "age_start": 4,
            "age_end": 13,
            "year_start": 1997,
            "year_end": 2006,
        },
        {
            "index": 2,
            "pillar": {"stem": "戊", "branch": "午"},
            "age_start": 14,
            "age_end": 23,
            "year_start": 2007,
            "year_end": 2016,
        },
    ]


def valid_reading_payload():
    domain = {
        "summary": "中性判断",
        "evidence": [{"point": "日主庚", "source": "day"}],
        "confidence_0_to_100": 60,
    }
    return {
        "summary": "总体平衡",
        "day_master_assessment": domain,
        "structure_assessment": domain,
        "career": domain,
        "wealth": domain,
        "relationship": domain,
        "health": domain,
        "timing": [
            {
                "period": "未来1-2年",
                "signal": "信息不足",
                "evidence": [{"point": "仅有四柱", "source": "month"}],
                "advice": "保守规划",
                "confidence_0_to_100": 40,
            }
        ],
        "risks": [{"risk": "决策摇摆", "why": "信息不足", "mitigation": "分阶段执行"}],
        "actions": [{"action": "做季度复盘", "reason": "提升稳定性", "time_horizon": "3个月"}],
        "uncertainty": ["缺少大运流年"],
        "confidence": {"overall_0_to_100": 55},
    }


def test_valid_structured_input_passes():
    data = valid_input()
    obj = CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)
    assert obj.bazi.day_master_stem == "庚"


def test_valid_input_without_luck_cycles_still_passes():
    data = valid_input()
    obj = CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)
    assert obj.bazi.luck_cycles is None


def test_valid_input_with_luck_cycles_passes():
    data = valid_input()
    data["bazi"]["luck_cycles"] = valid_luck_cycles()
    data["bazi"]["current_luck_cycle_index"] = 2
    obj = CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)
    assert obj.bazi.current_luck_cycle_index == 2
    assert len(obj.bazi.luck_cycles) == 2


def test_invalid_stem_fails():
    data = valid_input()
    data["bazi"]["four_pillars"]["year"]["stem"] = "A"
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_invalid_branch_fails():
    data = valid_input()
    data["bazi"]["four_pillars"]["year"]["branch"] = "A"
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_old_flat_four_pillars_fails_with_message():
    data = valid_input()
    data["bazi"]["four_pillars"] = "癸酉 丙辰 庚申 丙子"
    with pytest.raises(ValidationError) as exc:
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)
    assert "four_pillars must be structured as year/month/day/hour objects, not a flat string." in str(exc.value)


def test_day_master_gengjin_passes():
    data = valid_input()
    data["bazi"]["day_master"] = "庚金"
    obj = CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)
    assert obj.bazi.day_master_stem == "庚"


def test_day_master_geng_passes():
    data = valid_input()
    data["bazi"]["day_master"] = "庚"
    obj = CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)
    assert obj.bazi.day_master_stem == "庚"


def test_day_master_gengabc_fails():
    data = valid_input()
    data["bazi"]["day_master"] = "庚abc"
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_day_master_gengshuihuo_fails():
    data = valid_input()
    data["bazi"]["day_master"] = "庚水火"
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_llm_output_empty_evidence_fails():
    payload = valid_reading_payload()
    payload["career"]["evidence"] = []
    with pytest.raises(ValidationError):
        CustomerReading.model_validate(payload) if hasattr(CustomerReading, "model_validate") else CustomerReading.parse_obj(payload)


def test_health_absolute_dangerous_phrase_fails():
    payload = valid_reading_payload()
    payload["health"]["summary"] = "必定患癌症"
    with pytest.raises(ValidationError):
        CustomerReading.model_validate(payload) if hasattr(CustomerReading, "model_validate") else CustomerReading.parse_obj(payload)


def test_invalid_luck_cycle_stem_fails():
    data = valid_input()
    cycles = valid_luck_cycles()
    cycles[0]["pillar"]["stem"] = "A"
    data["bazi"]["luck_cycles"] = cycles
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_invalid_luck_cycle_branch_fails():
    data = valid_input()
    cycles = valid_luck_cycles()
    cycles[0]["pillar"]["branch"] = "A"
    data["bazi"]["luck_cycles"] = cycles
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_duplicate_luck_cycle_index_fails():
    data = valid_input()
    cycles = valid_luck_cycles()
    cycles[1]["index"] = 1
    data["bazi"]["luck_cycles"] = cycles
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_current_luck_cycle_index_missing_from_list_fails():
    data = valid_input()
    data["bazi"]["luck_cycles"] = valid_luck_cycles()
    data["bazi"]["current_luck_cycle_index"] = 99
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_current_luck_cycle_index_without_luck_cycles_fails():
    data = valid_input()
    data["bazi"]["current_luck_cycle_index"] = 1
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_luck_cycle_age_end_less_than_age_start_fails():
    data = valid_input()
    cycles = valid_luck_cycles()
    cycles[0]["age_start"] = 20
    cycles[0]["age_end"] = 10
    data["bazi"]["luck_cycles"] = cycles
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_luck_cycle_year_end_less_than_year_start_fails():
    data = valid_input()
    cycles = valid_luck_cycles()
    cycles[0]["year_start"] = 2020
    cycles[0]["year_end"] = 2019
    data["bazi"]["luck_cycles"] = cycles
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)


def test_luck_cycle_with_no_complete_range_fails():
    data = valid_input()
    data["bazi"]["luck_cycles"] = [
        {
            "index": 1,
            "pillar": {"stem": "丁", "branch": "巳"},
            "age_start": 4
        }
    ]
    with pytest.raises(ValidationError):
        CustomerInput.model_validate(data) if hasattr(CustomerInput, "model_validate") else CustomerInput.parse_obj(data)
