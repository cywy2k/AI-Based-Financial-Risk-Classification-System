import json
from bs4 import BeautifulSoup
import re
import os


def read_txt_file(file_path):
    """
    读取 TXT 文件内容
    """
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()


def clean_html(html_content):
    soup = BeautifulSoup(html_content, 'lxml')
    filtered_tags = []

    for tag in soup.find_all(True):
        if tag.name == 'span':
            style = tag.get('style', '')
            # 仅保留 font - weight:700 或 font - weight:400 样式
            new_style = ';'.join([s.strip() for s in style.split(';') if s.strip() in ['font-weight:700', 'font-weight:400']])
            if new_style:
                tag['style'] = new_style
            elif not style:
                pass
            else:
                del tag['style']
            # 检查标签内容长度
            if len(tag.get_text().strip()) > 4:
                filtered_tags.append(str(tag))

    merged_html = ''.join(filtered_tags)
    return merged_html


def split_content(html_content):
    soup = BeautifulSoup(html_content, 'lxml')
    result = []
    current_main_title = None
    current_sub_title = None
    current_content = []
    skip_flag = True
    spans = soup.find_all('span')
    i = 0
    while i < len(spans):
        element = spans[i]
        style = element.get('style', '')
        text = element.get_text().strip()
        if not text:
            i += 1
            continue

        if re.search(r'Item 1A', text, re.IGNORECASE):
            skip_flag = False
            i += 1
            continue

        if skip_flag:
            i += 1
            continue

        is_700 = 'font-weight:700' in style
        next_is_700 = False
        if i + 1 < len(spans):
            next_style = spans[i + 1].get('style', '')
            next_is_700 = 'font-weight:700' in next_style

        if is_700 and next_is_700:
            # 遇到新的大标题和小标题连续的情况
            if current_main_title and current_sub_title:
                if not result or current_main_title not in result[-1]:
                    result.append({current_main_title: {}})
                result[-1][current_main_title][current_sub_title] = ' '.join(current_content)
                current_content = []
            current_main_title = text
            current_sub_title = None
            i += 1
            next_element = spans[i]
            next_text = next_element.get_text().strip()
            current_sub_title = next_text
            i += 1
            while i < len(spans):
                next_element = spans[i]
                next_style = next_element.get('style', '')
                next_text = next_element.get_text().strip()
                if 'font-weight:400' in next_style:
                    current_content.append(next_text)
                    i += 1
                else:
                    break
        elif is_700:
            # 只有小标题的情况
            if current_sub_title:
                if current_main_title:
                    if not result or current_main_title not in result[-1]:
                        result.append({current_main_title: {}})
                    result[-1][current_main_title][current_sub_title] = ' '.join(current_content)
                else:
                    result_dict = result[-1] if result and isinstance(result[-1], dict) else {}
                    result_dict[current_sub_title] = ' '.join(current_content)
                    if not result or not isinstance(result[-1], dict):
                        result.append(result_dict)
                current_content = []
            current_sub_title = text
            i += 1
            while i < len(spans):
                next_element = spans[i]
                next_style = next_element.get('style', '')
                next_text = next_element.get_text().strip()
                if 'font-weight:400' in next_style:
                    current_content.append(next_text)
                    i += 1
                else:
                    break
        else:
            i += 1

    # 处理最后一个小标题的内容
    if current_main_title and current_sub_title:
        if not result or current_main_title not in result[-1]:
            result.append({current_main_title: {}})
        result[-1][current_main_title][current_sub_title] = ' '.join(current_content)
    elif current_sub_title:
        result_dict = result[-1] if result and isinstance(result[-1], dict) else {}
        result_dict[current_sub_title] = ' '.join(current_content)
        if not result or not isinstance(result[-1], dict):
            result.append(result_dict)

    return result


def save_results(results, output_file):
    """
    将结果保存为 JSON 文件
    """
    with open(output_file, 'w', encoding='utf-8') as file:
        json.dump(results, file, indent=4, ensure_ascii=False)


if __name__ == "__main__":
    input_folder = './Processed_Data'
    output_folder = './risk_factor'
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    for filename in os.listdir(input_folder):
        if filename.endswith('.txt'):
            file_path = os.path.join(input_folder, filename)
            file_name = os.path.splitext(os.path.basename(file_path))[0]
            output_file = os.path.join(output_folder, f"{file_name.replace('_1A', '')}_risk_factors.json")
            try:
                html_content = read_txt_file(file_path)
                if html_content:
                    cleaned_html = clean_html(html_content)
                    sections = split_content(cleaned_html)
                    if sections:
                        save_results(sections, output_file)
                    else:
                        print(f"警告: 文件 {file_path} 处理后结果为空，不保存。")
            except Exception as e:
                print(f"处理文件 {file_path} 时出现错误: {e}，跳过该文件。")