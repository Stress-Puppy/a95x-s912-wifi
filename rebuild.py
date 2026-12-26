"""Rebuild the private A95X test ZIP from the upstream ophub image and changed blocks."""
import gzip
from hashlib import sha256
from pathlib import Path
import lzma
import struct
import sys
import zipfile
import zlib

BASE_GZ = '1815fc8bd7fcc3fb23e0af2ac2a79ff1f07488337457be4f93fb3b3ef1b75260'
BASE_DISK = '9a3a86550efdba1f1757c00362bdcf53826c64f13f0b6d0ace82851fbe660201'
PATCH = '3eb06e0a800e59142404a67cf78fc2d62d32a3962891d7d059a49ebc6f05dd3d'
TARGET_DISK = '31befd79ffcbeb0f73abe03e3ac69379e2ea8b8ed419f939437ef4f9a90df860'
TARGET_GZ = '68e623a1ec869c77eb0f553527e9bf582c2aaf81b90b895ad46cb43ab40bac17'
TARGET_ZIP = '4e61879eeaa417f08c5586b7ecd6b8c1d5e8ae3bafda3e25cf1106c23fafa334'
IMAGE_NAME = 'A95X-S912-8223A-SR-QCA9377-OpenWrt-6.18.68-test1.img.gz'
ZIP_NAME = 'A95X-S912-8223A-SR-QCA9377-OpenWrt-WiFi-test1.zip'
GUIDE_NAME = 'A95X-板载WiFi测试说明.txt'
GUIDE = 'A95X · S912 · 2 GB + 16 GB\nFn-Link 8223A-SR（QCA9377，SDIO）无线测试版 1\n\n首选文件\nA95X-S912-8223A-SR-QCA9377-OpenWrt-6.18.68-test1.img.gz\n文件大小 348,523,132 字节。SHA-256 校验值见文末。\n\n先从空白 U 盘试机，暂时不要安装到内部 eMMC。写镜像会清空选中的 U 盘。\n本版按 A95X 对应的机型 210（Nexbox A1）制作。原包、早先的章鱼星球包均不含这次适配。\n\n一、第一次启动\n\n1. 准备一个可清空的 8 GB 或更大的 U 盘。用 balenaEtcher 选择上面 A95X 开头的 .img.gz，核对目标盘后写入并等待校验。若工具要求 .img，先解压一层，再选 .img。不要把压缩包当普通文件复制进 U 盘。\n2. 主板断电，插上 U 盘，用网线直连电脑，再通电。电脑网口设为自动获取地址。先断开与 192.168.1.1 冲突的其他网络，不要把盒子接入现有路由器的 LAN。\n3. 等待几分钟。浏览器访问 http://192.168.1.1 ，默认账号 root，默认密码 password。首次登录先更改管理密码。若仍进入安卓或原系统，说明没有从 U 盘启动，请先核实这块板的外部启动方式。不要盲目短接或刷入内置存储。\n4. 进入「状态 → 板载 Wi-Fi 检查」。正常情况下应看到板载接口已启用、设备编号 0271:0701、驱动已绑定、无线网卡已注册。可以直接把这个页面截图发给维护人员，不要发密码。\n5. 进入「网络 → 无线」。选择实际所在国家或地区，首次建议使用 2.4 GHz，20 MHz。新发现的这块网卡默认关闭热点，名称为 OpenWrt-A95X。\n\n二、按用途测试\n\n连接已有 Wi-Fi\n在「网络 → 无线」点扫描，选择已有路由器的网络并加入，填写密码。作为上网口时使用单独的 WWAN 接口并放在 WAN 防火墙区域，保留有线 LAN 管理口。上游和 LAN 若同为 192.168.1.x，先将 LAN 改到不同网段，例如 192.168.8.1，保存后通过新地址重新登录。检查是否获得上游 IP 并实际联网。\n\n给手机发热点\n先确认检查页的「发射热点」显示驱动支持。编辑接入点，设置自己的名称和 WPA2-PSK（AES）强密码，保存并应用后再启用。用手机连接并访问管理页。是否能上互联网还取决于主板上网口及路由设置。\n\n三、如果不工作\n\n• 如果只有「状态」里的检查页，先看 SDIO 设备编号。没有 0271:0701 时，请发该页和主板版本照片。需要核对模块、供电、时钟及复位接线。\n• 若检测到 0271:0701，但网卡未注册，请在「状态 → 内核日志」中查找 ath10k、sdio、firmware、board.bin 或 timeout，发出相关几行。请遮住个人信息。\n• 若网卡已注册但没有「网络 → 无线」，可由熟悉 OpenWrt 的人运行 wifi config 后重新登录。\n• 晶晨宝盒在「系统」菜单。初次测试期间不要用它执行安装、升级或恢复配置。这些操作可能覆盖本次适配。\n• 未写入 eMMC 时，先关机拔掉测试 U 盘即可尝试返回原来的启动系统。若需恢复原版 A1 设备树，在电脑上打开 U 盘的 BOOT 分区，用 stock/meson-gxm-nexbox-a1.dtb 覆盖 dtb/amlogic/meson-gxm-nexbox-a1.dtb。此操作只恢复原版 A1 启动硬件配置，通常会关闭板载 Wi-Fi。完整恢复 U 盘原始镜像需要重新写入原包。\n\n适配和验证范围\n\n底包为 ophub/amlogic-s9xxx-openwrt 的 OpenWrt main，2026-12-16，内核 6.18.68-ophub。\n保留其内核、原版晶晨宝盒、无线管理页面、ath10k_sdio 驱动、firmware-sdio-5.bin 和板级数据。沿用 A1 的千兆有线、USB、TF 和 eMMC 配置。补充 SDIO 四线、GPIOX_6 低有效复位、32.768 kHz 时钟、上电等待，初测把 SDIO 总线频率限制在 50 MHz。该数值并非 Wi-Fi 频段或实际网速。\n恢复原包随附的 iw 无线控制脚本，增加只读检查页。首次发现目标模块时默认停用热点，未预设密码时生成随机密钥。再次探测时保留已有无线设置。\n已完成压缩包、分区、启动文件、驱动依赖和软件模拟检查。模拟使用构造的设备信息，未实际在这块主板上启动、扫描或连接 Wi-Fi，未测试蓝牙。模块焊接和硬件批次有差异，需实机确认。\n\n项目与校验\n\n固件 https://github.com/ophub/amlogic-s9xxx-openwrt/blob/main/README.cn.md\n原包 https://github.com/ophub/amlogic-s9xxx-openwrt/releases/tag/OpenWrt_openwrt_main_save_2026.12\n晶晨宝盒 https://github.com/ophub/luci-app-amlogic\n无线模块 https://www.fn-link.com/amp/8223A-SR-Wi-Fi-Module-pd47636492.html\n同型号适配记录 https://github.com/ophub/amlogic-s9xxx-openwrt/issues/260\n\n测试版 SHA-256\n68e623a1ec869c77eb0f553527e9bf582c2aaf81b90b895ad46cb43ab40bac17\n\n原始 openwrt_official_amlogic_s912_k6.18.68_2026.12.16.img.gz 的 SHA-256\n1815fc8bd7fcc3fb23e0af2ac2a79ff1f07488337457be4f93fb3b3ef1b75260\n'

def digest(fp):
    h = sha256()
    while data := fp.read(1 << 20):
        h.update(data)
    return h.hexdigest()

def check(got, want, label):
    if got != want:
        raise ValueError(f'{label} failed {got!r} vs {want!r}')
    print(f'{label} verified {got}', flush=True)

def src_sha(path):
    with path.open('rb') as f:
        return digest(f)

def build(source, dest):
    dest.mkdir(parents=True, exist_ok=True)
    check(src_sha(source), BASE_GZ, 'Upstream SHA256')
    patch = Path('a95x-8223a-sr.delta.xz').read_bytes()
    check(sha256(patch).hexdigest(), PATCH, 'Delta SHA256')
    payload = lzma.decompress(patch)
    block = 4096
    check(len(payload), 206 * (block+4), 'Delta length')
    changes = dict(struct.iter_unpack('<I4096s', payload))
    check(len(changes), 206, 'Changed blocks')
    h, base = sha256(), sha256()
    z = zlib.compressobj(5, zlib.DEFLATED, -15)
    cr, size = 0, 0
    image = dest / IMAGE_NAME
    with gzip.open(source, 'rb') as raw, image.open('wb') as out:
        out.write(bytes.fromhex('1f8b0800000000000003'))
        while data := raw.read(1 << 20):
            base.update(data)
            data = bytearray(data)
            for pos in range(0, len(data), block):
                idx = (size + pos) // block
                if idx in changes:
                    data[pos:pos+block] = changes.pop(idx)
            size += len(data)
            cr = zlib.crc32(data, cr)
            h.update(data)
            out.write(z.compress(data))
        out.write(z.flush())
        out.write(struct.pack('<II', cr, size))
    check(base.hexdigest(), BASE_DISK, 'Upstream disk SHA256')
    check(len(changes), 0, 'Unapplied blocks')
    check(h.hexdigest(), TARGET_DISK, 'Patched disk SHA256')
    with gzip.open(image,'rb') as f:
        check(digest(f), TARGET_DISK, 'Gzip round trip SHA256')
    packed = src_sha(image)
    guide = GUIDE.replace(TARGET_GZ, packed).replace('348,523,132', f'{image.stat().st_size:,}')
    archive = dest / ZIP_NAME
    with zipfile.ZipFile(archive, 'w') as out:
        for name, stamp, method in [(GUIDE_NAME,(2026,12,26,16,2,50),8),(IMAGE_NAME,(2026,12,26,16,1,30),0)]:
            entry = zipfile.ZipInfo(name, stamp)
            entry.compress_type = method
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, guide.encode('utf8') if name == GUIDE_NAME else image.read_bytes())
    with zipfile.ZipFile(archive, 'r') as result:
        check(result.testzip(), None, 'ZIP CRC')
        with result.open(IMAGE_NAME) as file:
            check(digest(file), packed, 'ZIP firmware SHA256')
        check(result.read(GUIDE_NAME) == guide.encode('utf8'),True,'Instructions')
    final = src_sha(archive)
    print('ZIP SHA256', final)
    print('Byte-identical ZIP', final == TARGET_ZIP)
    (dest / 'release.md').write_text(
        'A95X S912 · 2 GB + 16 GB · Fn-Link 8223A-SR (QCA9377)\n\n'
        '请下载 Assets 中以 A95X-S912 开头的 ZIP，内含 OpenWrt 测试版和中文说明。先用空白 U 盘启动验证，暂不写入 eMMC。无线连接仍需实机测试。\n\n'
        '基于 [ophub OpenWrt main 2026.12.16](https://github.com/ophub/amlogic-s9xxx-openwrt/releases/tag/OpenWrt_openwrt_main_save_2026.12)，内核 6.18.68-ophub。\n\n'
        f'ZIP SHA-256 `{final}`\n\n镜像解压后 SHA-256 `{TARGET_DISK}`\n',encoding='utf-8')

if __name__ == '__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))
