"""Apply the small research-assistant branding delta to WorkSwarm v0.2.7 source."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def update_locale(path: Path, language: str) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    chat = data["chat"]
    if language == "zh":
        chat.update({
            "welcomeLogoAlt": "\u521b\u65b0\u9879\u76ee\u8c03\u7814\u52a9\u624b",
            "welcomeBubbleText": "\u63cf\u8ff0\u4f60\u7684\u521b\u65b0\u9879\u76ee\uff0c\u6211\u4f1a\u67e5\u627e\u771f\u5b9e\u6765\u6e90\u5e76\u6574\u7406\u7ade\u54c1\u8c03\u7814\u3002",
            "welcomeHeading": "\u4f60\u597d\uff0c\u6211\u662f\u521b\u65b0\u9879\u76ee\u8c03\u7814\u52a9\u624b\u3002",
        })
        chat["welcomeSuggestions"] = {
            "journey": "\u8c03\u7814\u9762\u5411\u5927\u5b66\u751f\u671f\u672b\u590d\u4e60\u7684 AI \u5b66\u4e60\u52a9\u624b\uff1a\u7ade\u54c1\u3001\u66ff\u4ee3\u65b9\u6848\u4e0e\u5dee\u5f02\u5316\u673a\u4f1a",
            "skills": "\u8c03\u7814\u9762\u5411\u72ec\u5c45\u9752\u5e74\u7684\u667a\u80fd\u690d\u7269\u517b\u62a4\u63d0\u9192\u5668\uff1a\u7ade\u54c1\u4e0e\u521b\u65b0\u673a\u4f1a",
        }
        chat["groupCreateWelcomeBrand"] = "\u521b\u65b0\u9879\u76ee\u8c03\u7814\u52a9\u624b"
        chat["groupCreateWelcomeSuffix"] = "\u7528\u771f\u5b9e\u6765\u6e90\uff0c\u53d1\u73b0\u7ade\u54c1\u4e0e\u5dee\u5f02\u5316\u673a\u4f1a"
    else:
        chat.update({
            "welcomeLogoAlt": "Innovation Research Agent",
            "welcomeBubbleText": "Describe your innovation. I will research real sources and organize a competitor report.",
            "welcomeHeading": "Hi, I'm Innovation Research Agent.",
        })
        chat["welcomeSuggestions"] = {
            "journey": "Research an AI study assistant for university finals: competitors, alternatives, and differentiation",
            "skills": "Research a smart plant-care reminder for young adults living alone",
        }
        chat["groupCreateWelcomeBrand"] = "Innovation Research Agent"
        chat["groupCreateWelcomeSuffix"] = "Find competitors and evidence-backed opportunities."
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(frontend: Path) -> None:
    index = frontend / "index.html"
    text = index.read_text(encoding="utf-8")
    title = "<title>WorkSwarm</title>"
    branded = "<title>Innovation Research Agent</title>"
    if title in text:
        text = text.replace(title, branded, 1)
    elif branded not in text:
        raise SystemExit("Expected the WorkSwarm v0.2.7 page title")
    index.write_text(text, encoding="utf-8")
    update_locale(frontend / "src" / "i18n" / "locales" / "zh.json", "zh")
    update_locale(frontend / "src" / "i18n" / "locales" / "en.json", "en")
    chat_panel = frontend / "src" / "components" / "ChatPanel" / "index.tsx"
    source = chat_panel.read_text(encoding="utf-8")
    start = source.find("function WelcomeHeading() {")
    end = source.find("function GroupCreateWelcomeHeading() {", start)
    if start < 0 or end < 0:
        raise SystemExit("Expected the WorkSwarm v0.2.7 welcome heading component")
    heading = '''function WelcomeHeading() {
  const { i18n } = useTranslation();
  const isZh = i18n.language.startsWith('zh');

  return (
    <>
      <span className="chat-welcome__heading-highlight">
        {isZh ? '\u521b\u65b0\u9879\u76ee\u8c03\u7814\u52a9\u624b' : 'Innovation Research Agent'}
      </span>
      <span>
        {isZh ? '\u7528\u771f\u5b9e\u6765\u6e90\u627e\u5230\u7ade\u54c1\u548c\u4ea7\u54c1\u673a\u4f1a' : 'Find competitors and product opportunities with real sources.'}
      </span>
    </>
  );
}

'''
    source = source[:start] + heading + source[end:]
    chat_panel.write_text(source, encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: brand_workswarm.py <workswarm-frontend-source-dir>")
    main(Path(sys.argv[1]).resolve())
