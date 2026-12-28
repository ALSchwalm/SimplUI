import os
import pytest


@pytest.fixture(autouse=True)
def setup_routing(page):
    def handle_route(route):
        url = route.request.url
        if "unpkg.com/lucide" in url:
            route.fulfill(
                content_type="application/javascript",
                body="window.lucide = { createIcons: () => {} };",
            )
        elif url.endswith("/static/app.js"):
            with open("static/app.js", "r", encoding="utf-8") as f:
                route.fulfill(content_type="application/javascript", body=f.read())
        elif url.endswith("/static/styles.css"):
            with open("static/styles.css", "r", encoding="utf-8") as f:
                route.fulfill(content_type="text/css", body=f.read())
        elif "api/config" in url:
            route.fulfill(
                content_type="application/json",
                body='{"comfy_url": "", "workflows": [], "sliders": {}}',
            )
        else:
            route.continue_()

    page.route("**", handle_route)


def test_lora_loader_slider_range_clamped_to_5(page):
    abs_path = os.path.abspath("static/index.html")
    page.goto(f"file://{abs_path}")

    result = page.evaluate("""() => {
        const workflow = {
            "10": {
                "class_type": "LoraLoader",
                "_meta": { "title": "Load LoRA" },
                "inputs": {
                    "lora_name": "style.safetensors",
                    "strength_model": 1.0,
                    "strength_clip": 0.8
                }
            }
        };
        const objectInfo = {
            "LoraLoader": {
                "input": {
                    "required": {
                        "lora_name": [["style.safetensors", "other.safetensors"]],
                        "strength_model": ["FLOAT", { "default": 1.0, "min": -100.0, "max": 100.0, "step": 0.01 }],
                        "strength_clip": ["FLOAT", { "default": 1.0, "min": -100.0, "max": 100.0, "step": 0.05 }]
                    }
                }
            }
        };
        return extractWorkflowInputs(workflow, objectInfo, {});
    }""")

    assert len(result) == 1
    inputs = {inp["name"]: inp for inp in result[0]["inputs"]}

    assert inputs["lora_name"]["type"] == "enum"

    assert inputs["strength_model"]["type"] == "slider"
    assert inputs["strength_model"]["min"] == -5
    assert inputs["strength_model"]["max"] == 5
    assert inputs["strength_model"]["step"] == 0.01

    assert inputs["strength_clip"]["type"] == "slider"
    assert inputs["strength_clip"]["min"] == -5
    assert inputs["strength_clip"]["max"] == 5
    assert inputs["strength_clip"]["step"] == 0.05


def test_lora_node_rendered_dom_range_attributes(page):
    abs_path = os.path.abspath("static/index.html")
    page.goto(f"file://{abs_path}")

    page.evaluate("""() => {
        state.currentWorkflowName = 'lora_test';
        state.currentWorkflowJson = {
            "10": {
                "class_type": "LoraLoaderModelOnly",
                "_meta": { "title": "Load LoRA Model Only" },
                "inputs": {
                    "lora_name": "detail.safetensors",
                    "strength_model": 0.75
                }
            }
        };
        state.objectInfo = {
            "LoraLoaderModelOnly": {
                "input": {
                    "required": {
                        "lora_name": [["detail.safetensors"]],
                        "strength_model": ["FLOAT", { "default": 1.0, "min": -100.0, "max": 100.0, "step": 0.01 }]
                    }
                }
            }
        };
        state.sliders = {};
        renderDynamicControls();
    }""")

    slider = page.locator("#dynamic-controls-container input[type='range']")
    assert slider.count() == 1
    assert slider.get_attribute("min") == "-5"
    assert slider.get_attribute("max") == "5"
    assert slider.get_attribute("step") == "0.01"
    assert slider.input_value() == "0.75"


def test_lora_node_without_object_info_and_by_title(page):
    abs_path = os.path.abspath("static/index.html")
    page.goto(f"file://{abs_path}")

    result = page.evaluate("""() => {
        const workflow = {
            "1": {
                "class_type": "LoraLoaderModelOnly",
                "_meta": { "title": "Style" },
                "inputs": {
                    "strength_model": 1.0
                }
            },
            "2": {
                "class_type": "CustomWeightNode",
                "_meta": { "title": "My Custom LoRA" },
                "inputs": {
                    "scale": 0.5
                }
            }
        };
        return extractWorkflowInputs(workflow, null, {});
    }""")

    nodes = {node["node_id"]: node for node in result}

    s1 = nodes["1"]["inputs"][0]
    assert s1["type"] == "slider"
    assert s1["min"] == -5
    assert s1["max"] == 5
    assert s1["step"] == 0.01

    s2 = nodes["2"]["inputs"][0]
    assert s2["type"] == "slider"
    assert s2["min"] == -5
    assert s2["max"] == 5
    assert s2["step"] == 0.01


def test_non_lora_node_preserves_object_info_range(page):
    abs_path = os.path.abspath("static/index.html")
    page.goto(f"file://{abs_path}")

    result = page.evaluate("""() => {
        const workflow = {
            "5": {
                "class_type": "ModelSamplingAuraFlow",
                "_meta": { "title": "ModelSamplingAuraFlow" },
                "inputs": {
                    "shift": 3.0
                }
            }
        };
        const objectInfo = {
            "ModelSamplingAuraFlow": {
                "input": {
                    "required": {
                        "shift": ["FLOAT", { "default": 1.73, "min": 0.0, "max": 100.0, "step": 0.01 }]
                    }
                }
            }
        };
        return extractWorkflowInputs(workflow, objectInfo, {});
    }""")

    inp = result[0]["inputs"][0]
    assert inp["type"] == "slider"
    assert inp["min"] == 0.0
    assert inp["max"] == 100.0
    assert inp["step"] == 0.01
