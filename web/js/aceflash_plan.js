import { app } from "../../scripts/app.js";
import { buttonRow, warned } from "./aceflash_controls.js";

const planNodes = new Set(["AceFlashPlan", "AceFlashSelectPlan", "AceFlashGenerateSong", "AceFlashRenderPlan"]);

function save(text, extension) {
    const link = document.createElement("a");
    const file = new Blob([text], {type: "text/plain;charset=utf-8"});
    link.href = URL.createObjectURL(file);
    link.download = "ace-music." + extension;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
}

function actions(node) {
    const get = () => node.properties?.ace_flash_result;
    const act = (key, action) => async () => {
        const result = get();
        const text = key ? result?.[key] : result && JSON.stringify(result, null, 2);
        if (!text) {
            await warned("Run the node with a score and plan first.");
            return;
        }
        try {
            await action(text);
        } catch (error) {
            await warned(String(error));
        }
    };
    const copy = text => navigator.clipboard.writeText(text);
    const buttons = [
        {label: "Copy ABC", onClick: act("score_abc", copy)},
        {label: "Copy YAML", onClick: act("plan_yaml", copy)},
        {label: ".abc", onClick: act("score_abc", text => save(text, "abc"))},
        {label: ".json", onClick: act(null, text => save(text, "json"))},
    ];
    const row = buttonRow(node, "ace_flash_files", buttons);
    const link = document.createElement("a");
    link.href = "https://acemusic.ai";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "ACE Music";
    link.style.cssText = "color:#83cfff;align-self:center;white-space:nowrap";
    row.buttons[0].parentElement.appendChild(link);
}

app.registerExtension({
    name: "ace_flash.plan",
    beforeRegisterNodeDef(type, data) {
        if (!planNodes.has(data.name)) return;
        const created = type.prototype.onNodeCreated;
        type.prototype.onNodeCreated = function () {
            const result = created?.apply(this, arguments);
            actions(this);
            return result;
        };
        const executed = type.prototype.onExecuted;
        type.prototype.onExecuted = function (message) {
            const result = executed?.apply(this, arguments);
            const text = message?.ace_flash_plan?.[0];
            if (text) this.properties.ace_flash_result = JSON.parse(text);
            return result;
        };
    },
});
