"""
WinSpy - Windows UI 탐색기
PC 프로그램의 UI 구조를 파악하여 자동화에 활용

사용법:
  pip install pywinauto
  python winspy.py

기능:
  1. 열린 창 목록
  2. 선택한 창의 UI 트리 전체 덤프
  3. 텍스트 검색
  4. 실시간 텍스트 변화 모니터링
  5. JSON 내보내기
"""

import json
import os
import re
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def list_windows():
    """모든 보이는 창 목록"""
    from pywinauto import Desktop
    desktop = Desktop(backend="uia")
    windows = []
    for win in desktop.windows():
        try:
            title = win.window_text()
            if title.strip():
                rect = win.rectangle()
                windows.append({
                    "title": title,
                    "handle": win.handle,
                    "class": win.friendly_class_name(),
                    "rect": f"{rect.left},{rect.top},{rect.right},{rect.bottom}",
                    "size": f"{rect.width()}x{rect.height()}",
                })
        except Exception:
            continue
    return windows


def dump_ui_tree(win, max_depth=10):
    """UI 트리 전체 덤프 (재귀)"""
    results = []

    def walk(element, depth=0):
        if depth > max_depth:
            return
        try:
            info = {
                "depth": depth,
                "type": element.friendly_class_name(),
                "text": element.window_text() or "",
                "auto_id": "",
                "rect": "",
                "enabled": True,
                "visible": True,
            }
            try:
                info["auto_id"] = element.automation_id()
            except Exception:
                pass
            try:
                rect = element.rectangle()
                info["rect"] = f"{rect.left},{rect.top},{rect.right},{rect.bottom}"
                info["size"] = f"{rect.width()}x{rect.height()}"
            except Exception:
                pass
            try:
                info["enabled"] = element.is_enabled()
            except Exception:
                pass
            try:
                info["visible"] = element.is_visible()
            except Exception:
                pass

            results.append(info)

            for child in element.children():
                walk(child, depth + 1)
        except Exception:
            pass

    walk(win)
    return results


def print_tree(tree, show_empty=False):
    """트리를 보기 좋게 출력"""
    for item in tree:
        text = item["text"]
        if not show_empty and not text.strip():
            continue
        indent = "  " * item["depth"]
        type_str = item["type"]
        auto_id = item.get("auto_id", "")
        size = item.get("size", "")
        line = f"{indent}[{type_str}] \"{text}\""
        if auto_id:
            line += f"  (id={auto_id})"
        if size:
            line += f"  ({size})"
        print(line)


def search_text(tree, keyword):
    """UI 트리에서 텍스트 검색"""
    found = []
    for item in tree:
        if keyword.lower() in item["text"].lower():
            found.append(item)
        if keyword.lower() in item.get("auto_id", "").lower():
            found.append(item)
    return found


def monitor_texts(win, interval=2, duration=60):
    """실시간 텍스트 변화 감지"""
    print(f"\n{duration}초간 텍스트 변화 모니터링 ({interval}초 간격)...")
    print("Ctrl+C로 중지\n")

    prev_texts = {}
    start = time.time()

    while time.time() - start < duration:
        try:
            current = {}
            for child in win.descendants():
                try:
                    text = child.window_text()
                    ctrl_type = child.friendly_class_name()
                    key = f"{ctrl_type}_{child.rectangle().left}_{child.rectangle().top}"
                    if text and text.strip():
                        current[key] = text.strip()
                except Exception:
                    continue

            # 변화 감지
            for key, text in current.items():
                if key not in prev_texts:
                    if prev_texts:  # 첫 번째 스캔은 건너뜀
                        print(f"  [+NEW] {key}: \"{text}\"")
                elif prev_texts[key] != text:
                    print(f"  [CHG] {key}: \"{prev_texts[key]}\" → \"{text}\"")

            for key in prev_texts:
                if key not in current:
                    print(f"  [-DEL] {key}: \"{prev_texts[key]}\"")

            prev_texts = current
            time.sleep(interval)

        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"  [ERR] {e}")
            time.sleep(interval)

    print(f"\n모니터링 종료 (요소 {len(prev_texts)}개 추적)")


def export_json(data, filename):
    """JSON 파일로 내보내기"""
    path = os.path.join(SCRIPT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"[OK] 저장: {path}")
    return path


def connect_window(title_keyword):
    """키워드로 창 연결"""
    from pywinauto import Application
    try:
        app = Application(backend="uia").connect(title_re=f".*{title_keyword}.*", timeout=5)
        win = app.window(title_re=f".*{title_keyword}.*")
        return win
    except Exception:
        pass
    try:
        app = Application(backend="win32").connect(title_re=f".*{title_keyword}.*", timeout=5)
        win = app.window(title_re=f".*{title_keyword}.*")
        return win
    except Exception:
        pass
    return None


def main_menu():
    print("\n" + "=" * 50)
    print("  WinSpy - Windows UI 탐색기")
    print("=" * 50)

    while True:
        print("\n[메뉴]")
        print("  1. 열린 창 목록")
        print("  2. 창 선택 → UI 트리 덤프")
        print("  3. 창 선택 → 텍스트 검색")
        print("  4. 창 선택 → 실시간 모니터링")
        print("  5. 전체 스캔 (모든 창 + 모든 텍스트)")
        print("  0. 종료")

        choice = input("\n선택: ").strip()

        if choice == "1":
            print("\n열린 창 목록:")
            windows = list_windows()
            for i, w in enumerate(windows):
                print(f"  {i+1}. [{w['class']}] \"{w['title']}\"  ({w['size']})")
            print(f"\n총 {len(windows)}개")

            # JSON 저장 옵션
            save = input("\nJSON 저장? (y/n): ").strip().lower()
            if save == "y":
                export_json(windows, "windows_list.json")

        elif choice in ("2", "3", "4"):
            keyword = input("창 제목 키워드: ").strip()
            if not keyword:
                continue

            print(f"'{keyword}' 검색 중...")
            win = connect_window(keyword)
            if not win:
                print(f"[!] '{keyword}' 포함 창을 찾을 수 없습니다.")
                continue

            title = win.window_text()
            print(f"[OK] 연결: \"{title}\"")

            if choice == "2":
                print("\nUI 트리 덤프 중... (시간이 걸릴 수 있음)")
                tree = dump_ui_tree(win)
                print(f"\n총 {len(tree)}개 요소:\n")

                # 텍스트 있는 요소만 표시
                show_all = input("빈 텍스트도 표시? (y/n, 기본 n): ").strip().lower()
                print_tree(tree, show_empty=(show_all == "y"))

                # 저장
                save = input("\nJSON 저장? (y/n): ").strip().lower()
                if save == "y":
                    safe_title = re.sub(r'[^\w]', '_', title)[:20]
                    filename = f"uitree_{safe_title}.json"
                    export_json(tree, filename)

            elif choice == "3":
                search = input("검색할 텍스트: ").strip()
                if not search:
                    continue
                print(f"\nUI 트리 스캔 중...")
                tree = dump_ui_tree(win)
                found = search_text(tree, search)
                if found:
                    print(f"\n'{search}' 포함 요소 {len(found)}개:\n")
                    for item in found:
                        indent = "  " * item["depth"]
                        print(f"  {indent}[{item['type']}] \"{item['text']}\"  (id={item.get('auto_id','')})  {item.get('size','')}")
                else:
                    print(f"\n'{search}' 포함 요소 없음")
                    print("\n전체 텍스트 목록:")
                    texts = set()
                    for item in tree:
                        if item["text"].strip():
                            texts.add(item["text"].strip())
                    for t in sorted(texts):
                        print(f"  [{t}]")

            elif choice == "4":
                dur = input("모니터링 시간(초, 기본 60): ").strip()
                duration = int(dur) if dur.isdigit() else 60
                monitor_texts(win, interval=2, duration=duration)

        elif choice == "5":
            print("\n전체 스캔: 모든 창의 텍스트 수집 중...")
            windows = list_windows()
            all_data = []
            for w in windows:
                try:
                    win = connect_window(re.escape(w["title"]))
                    if not win:
                        continue
                    tree = dump_ui_tree(win, max_depth=3)
                    texts = [item["text"] for item in tree if item["text"].strip()]
                    all_data.append({
                        "title": w["title"],
                        "class": w["class"],
                        "text_count": len(texts),
                        "texts": texts[:50],
                    })
                    print(f"  [{w['class']}] \"{w['title']}\" → {len(texts)}개 텍스트")
                except Exception:
                    continue

            filename = f"full_scan_{time.strftime('%Y%m%d_%H%M%S')}.json"
            export_json(all_data, filename)

        elif choice == "0":
            print("종료")
            break


if __name__ == "__main__":
    main_menu()
