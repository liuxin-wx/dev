import json


def svg_logo(bg: str, inner: str) -> str:
    return (
        '<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">'
        '<circle cx="32" cy="32" r="31" fill="%s"/>%s</svg>' % (bg, inner)
    )


def svg_letters(text: str, size: int) -> str:
    return (
        '<text x="32" y="39" text-anchor="middle" fill="#fff" font-size="%s" '
        'font-weight="800" font-family="Arial Black,Arial,sans-serif">%s</text>'
        % (size, text)
    )


YTO_MARK = (
    '<path fill="#fff" d="M16 36c3-16 18-24 32-16 1 7-6 14-13 19 7-11 10-18 6-24-12 5-20 12-25 21z"/>'
    '<path fill="#fff" d="M24 20c10-8 22-4 26 8-9-3-16 1-20 10-2-7-4-14-6-18z"/>'
    '<circle cx="44" cy="22" r="3.2" fill="#fff"/>'
)


def _row(courier_id, brand, brand_en, hotline, website, package_type, prefixes, digits, letters, logo):
    return {
        "id": courier_id,
        "brand": brand,
        "brand_en": brand_en,
        "hotline": hotline,
        "website": website,
        "package_type": package_type,
        "prefixes": json.dumps(prefixes, ensure_ascii=False),
        "digits": digits,
        "letters": letters,
        "logo_svg": logo,
    }


COURIERS = [
    _row("sf", "顺丰快递", "SF EXPRESS", "95338", "www.sf-express.com", "填单电码", ["SF5156"], 9, 0, svg_logo("#111", svg_letters("SF", 18))),
    _row("yto", "圆通速递", "YTO EXPRESS", "95554", "www.yto.net.cn", "快递包裹", ["YT25280"], 8, 0, svg_logo("#5B2C90", YTO_MARK)),
    _row("zto", "中通快递", "ZTO EXPRESS", "95311", "www.zto.com", "快递包裹", ["7353"], 10, 0, svg_logo("#005BAC", svg_letters("中通", 14))),
    _row("sto", "申通快递", "STO EXPRESS", "95543", "www.sto.cn", "快递包裹", ["77203"], 10, 0, svg_logo("#1A8B3A", svg_letters("STO", 16))),
    _row("yd", "韵达快递", "YUNDA", "95546", "www.yundaex.com", "快递包裹", ["43415", "31250"], 10, 0, svg_logo("#E60012", svg_letters("韵达", 14))),
    _row("jt", "极兔速递", "J&T EXPRESS", "950616", "www.jtexpress.com.cn", "快递包裹", ["JT"], 13, 0, svg_logo("#E60012", svg_letters("JT", 18))),
    _row("jd", "京东物流", "JDL", "400-606-5500", "www.jdl.com", "快递包裹", ["JD"], 11, 2, svg_logo("#E1251B", svg_letters("京东", 14))),
    _row("ems", "邮政EMS", "CHINA POST EMS", "11183", "www.ems.com.cn", "快递包裹", ["934"], 10, 0, svg_logo("#007A3D", svg_letters("EMS", 15))),
    _row("post", "中国邮政", "CHINA POST", "11185", "www.chinapost.com.cn", "快递包裹", [""], 13, 0, svg_logo("#007A3D", svg_letters("邮政", 14))),
    _row("db", "德邦快递", "DEPPON", "95353", "www.deppon.com", "快递包裹", ["DPK"], 12, 0, svg_logo("#004EA2", svg_letters("德邦", 14))),
    _row("dpl", "德邦物流", "DEPPON LOGISTICS", "95353", "www.deppon.com", "物流包裹", ["DPL"], 12, 0, svg_logo("#004EA2", svg_letters("物流", 14))),
    _row("best", "百世快递", "BEST EXPRESS", "95320", "www.800best.com", "快递包裹", ["HT"], 12, 0, svg_logo("#F36C21", svg_letters("百世", 14))),
    _row("uc", "优速快递", "UC EXPRESS", "400-1111-119", "www.uce.cn", "快递包裹", ["UC"], 12, 0, svg_logo("#E60012", svg_letters("优速", 14))),
    _row("ane", "安能物流", "ANE", "95333", "www.ane56.com", "快递包裹", ["AN"], 12, 0, svg_logo("#0B5ED7", svg_letters("安能", 14))),
    _row("tt", "天天快递", "TTK EXPRESS", "400-188-8888", "www.ttkdex.com", "快递包裹", ["TT"], 12, 0, svg_logo("#E4002B", svg_letters("天天", 14))),
    _row("ky", "跨越速运", "KYEXPRESS", "95324", "www.ky-express.com", "快递包裹", ["KY"], 12, 0, svg_logo("#1A1A1A", svg_letters("跨越", 14))),
]

SAMPLE = {
    "courier_id": "sf",
    "brand": "顺丰快递",
    "brand_en": "SF EXPRESS",
    "corner": "填单电码",
    "hotline": "95338",
    "website": "www.sf-express.com",
    "print_date": "2026-09-07",
    "print_time": "11时48分",
    "page_no": "1/1",
    "piece_mark": "1/1",
    "waybill_no": "SF5156789699285",
    "recv_name": "沙**",
    "recv_phone": "150****3221",
    "recv_province": "河南省",
    "recv_city": "南阳市",
    "recv_district": "方城县",
    "recv_community": "梧桐公馆",
    "recv_door": "3幢1单元501",
    "send_name": "惠**",
    "send_phone": "191****59",
    "send_addr": "广西百色市凌云玉洪瑶族乡",
    "qty": "5",
    "seq": "5",
    "product": "日用品",
    "inspected": "已验视",
}

BACKGROUND_FILES = [
    "123814b1243506a384ac2b8b139b1e28.jpg",
    "398737bdd88b46a35b4faa662661d15c.jpg",
    "39ca2a0ba06d41f5c007d69289f6def1.jpg",
    "50a69d0ea956be9a7df340e350ec6def.jpg",
    "70ba7c6cd853f74f8ce1a439362c956e.jpg",
    "752207c6e74ca360c02e746ebaafd2e6.jpg",
    "8c6f7d7e5a76f83eaeaebd3a34c85b5c.jpg",
    "936f8fe305e51801039975987cec09ed.jpg",
    "9cfd90c99c10e38224ceda471e9193d7.jpg",
    "b209f81b7242854ab076a449c703dc42.jpg",
    "dede5cae74cb37a86da006db5a6ced89.jpg",
    "ed35f0bc8a07bcd54409604244e1051e.jpg",
    "f22acb695583232a73c4a444478851d0.jpg",
]
