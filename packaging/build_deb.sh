#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PKG_NAME="pardus-f-klavye"
VERSION="2.0.0"
ARCH="all"
BUILD_DIR="${ROOT_DIR}/build/deb/${PKG_NAME}_${VERSION}_${ARCH}"
OUT_DEB="${ROOT_DIR}/dist/${PKG_NAME}_${VERSION}_${ARCH}.deb"

rm -rf "${BUILD_DIR}"
mkdir -p "${BUILD_DIR}/DEBIAN"
mkdir -p "${BUILD_DIR}/usr/lib/pardus-f-klavye"
mkdir -p "${BUILD_DIR}/usr/bin"
mkdir -p "${BUILD_DIR}/usr/share/applications"
mkdir -p "${BUILD_DIR}/usr/share/icons/hicolor/scalable/apps"
mkdir -p "${BUILD_DIR}/usr/share/icons/hicolor/48x48/apps"
mkdir -p "${BUILD_DIR}/usr/share/icons/hicolor/128x128/apps"
mkdir -p "${BUILD_DIR}/usr/share/icons/hicolor/256x256/apps"
mkdir -p "${ROOT_DIR}/dist"

cp -r "${ROOT_DIR}/pardus_f_klavye" "${BUILD_DIR}/usr/lib/pardus-f-klavye/"
find "${BUILD_DIR}/usr/lib/pardus-f-klavye" -name "__pycache__" -type d -exec rm -rf {} +

cp "${ROOT_DIR}/packaging/pardus-f-klavye.desktop" "${BUILD_DIR}/usr/share/applications/pardus-f-klavye.desktop"
cp "${ROOT_DIR}/assets/pardus-f-klavye.svg" "${BUILD_DIR}/usr/share/icons/hicolor/scalable/apps/pardus-f-klavye.svg"
cp "${ROOT_DIR}/assets/icons/48x48.png" "${BUILD_DIR}/usr/share/icons/hicolor/48x48/apps/pardus-f-klavye.png"
cp "${ROOT_DIR}/assets/icons/128x128.png" "${BUILD_DIR}/usr/share/icons/hicolor/128x128/apps/pardus-f-klavye.png"
cp "${ROOT_DIR}/assets/icons/256x256.png" "${BUILD_DIR}/usr/share/icons/hicolor/256x256/apps/pardus-f-klavye.png"

cat <<'EOF' > "${BUILD_DIR}/usr/bin/pardus-f-klavye"
#!/usr/bin/env bash
export PYTHONPATH="/usr/lib/pardus-f-klavye${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m pardus_f_klavye.main "$@"
EOF
chmod 755 "${BUILD_DIR}/usr/bin/pardus-f-klavye"

cat <<EOF > "${BUILD_DIR}/DEBIAN/control"
Package: ${PKG_NAME}
Version: ${VERSION}
Section: education
Priority: optional
Architecture: ${ARCH}
Maintainer: Pardus F Klavye Gelistiricileri <dev@pardus-f-klavye.local>
Depends: python3 (>= 3.10), python3-pyqt6, python3-pyqt6.qtmultimedia
Description: Pardus icin gelismis Turkce F Klavye ogrenme uygulamasi
 TS 2117 Turkce F Klavye duzenini 24 asamali mufredat, sanal F klavye
 donusturucusu, canli parmak rehberi, tus isi haritasi, akilli zayif tus
 antrenmani ve Zabit Katipligi 3 dakika sinav simulasyonu ile ogretir.
EOF

dpkg-deb --build --root-owner-group "${BUILD_DIR}" "${OUT_DEB}"
echo "Paket olusturuldu: ${OUT_DEB}"
