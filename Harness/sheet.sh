# sheet.sh <测试目录名> <输出名> [开始] [张数]
out="$(cygpath -m "$(dirname "$0")/out")"
powershell -NoProfile -ExecutionPolicy Bypass -File "$(cygpath -m "$(dirname "$0")/sheet.ps1")" "${out:?}/${1:?}/Saved/Screenshots/WindowsEditor" "${out:?}/${2:?}.png" "${3:-0}" "${4:-12}"
