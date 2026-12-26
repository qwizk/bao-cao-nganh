"""Gom tin/báo cáo ngành từ Google News RSS và tạo trang site/index.html."""
import json, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

# Muốn thêm/bớt ngành hoặc đổi từ khóa thì sửa ở đây.
NGANH = {
    "Điện lực": '"ngành điện" OR "cổ phiếu điện"',
    "BĐS Khu công nghiệp": '"bất động sản khu công nghiệp"',
    "Cảng biển - Logistics": '"ngành cảng biển" OR "ngành logistics" OR "cổ phiếu cảng biển"',
    "Bán lẻ & Tiêu dùng thiết yếu": '"ngành bán lẻ" OR "ngành tiêu dùng" OR "cổ phiếu bán lẻ"',
    "Thép & VLXD": '"ngành thép" OR "ngành vật liệu xây dựng" OR "cổ phiếu thép"',
    "Dầu khí (thượng nguồn)": '"dầu khí thượng nguồn" OR "cổ phiếu dầu khí" OR PVS OR PVD',
    "Ngân hàng": '"ngành ngân hàng" OR "cổ phiếu ngân hàng"',
    "Công nghệ thông tin": '"ngành công nghệ thông tin" OR "cổ phiếu công nghệ"',
    "Cao su": '"ngành cao su" OR "cổ phiếu cao su"',
    "Hóa chất & Phân bón": '"ngành phân bón" OR "ngành hóa chất" OR "cổ phiếu phân bón"',
    "Dược phẩm": '"ngành dược" OR "cổ phiếu dược"',
    "BĐS nhà ở": '"bất động sản nhà ở" OR "cổ phiếu bất động sản"',
    "Chứng khoán": '"ngành chứng khoán" OR "cổ phiếu chứng khoán"',
    "Dệt may & Thủy sản": '"ngành dệt may" OR "ngành thủy sản" OR "cổ phiếu dệt may" OR "cổ phiếu thủy sản"',
}
GIU_NGAY = 90
VN = timezone(timedelta(hours=7))
ROOT = Path(__file__).parent
BAO_CAO = re.compile(r"báo cáo|triển vọng|khuyến nghị|phân tích|dự báo|định giá", re.I)

def tai(query):
    q = urllib.parse.quote(f"({query}) when:30d")
    url = f"https://news.google.com/rss/search?q={q}&hl=vi&gl=VN&ceid=VN:vi"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def doc_rss(xml, nganh):
    for it in ET.fromstring(xml).iter("item"):
        title, link = it.findtext("title", "").strip(), it.findtext("link", "").strip()
        if not title or not link.startswith("http"):
            continue
        try:
            ngay = parsedate_to_datetime(it.findtext("pubDate", "")).astimezone(VN)
        except (TypeError, ValueError):
            continue
        nguon = it.findtext("source", "").strip()
        if nguon:
            title = title.removesuffix(f" - {nguon}")
        yield {"nganh": nganh, "tieude": title, "link": link, "nguon": nguon,
               "ngay": ngay.isoformat(), "baocao": bool(BAO_CAO.search(title))}

def main():
    data_file = ROOT / "data.json"
    cu = json.loads(data_file.read_text("utf-8")) if data_file.exists() else []
    kho = {(x["nganh"], x["tieude"]): x for x in cu}
    loi = []
    for nganh, query in NGANH.items():
        try:
            for x in doc_rss(tai(query), nganh):
                kho[(x["nganh"], x["tieude"])] = x
        except Exception as e:
            loi.append(nganh)
            print(f"Lỗi {nganh}: {e}", file=sys.stderr)
        time.sleep(1)
    if len(loi) == len(NGANH):
        sys.exit("Không tải được ngành nào, giữ nguyên trang cũ.")
    han = datetime.now(VN) - timedelta(days=GIU_NGAY)
    tin = sorted((x for x in kho.values() if datetime.fromisoformat(x["ngay"]) >= han),
                 key=lambda x: x["ngay"], reverse=True)
    data_file.write_text(json.dumps(tin, ensure_ascii=False, indent=1), "utf-8")
    meta = {"capnhat": datetime.now(VN).strftime("%H:%M %d/%m/%Y"),
            "nganh": list(NGANH), "loi": loi, "tin": tin}
    blob = json.dumps(meta, ensure_ascii=False).replace("<", "\\u003c")
    html = (ROOT / "template.html").read_text("utf-8").replace("__DATA__", blob)
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site" / "index.html").write_text(html, "utf-8")
    print(f"Xong: {len(tin)} tin, lỗi {len(loi)} ngành")

if __name__ == "__main__":
    main()
