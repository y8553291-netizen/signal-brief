#!/bin/bash
# 把 Mac 桌面的 Signal 小组件（Übersicht）换成网站上的最新版。
#   curl -fsSL https://y8553291-netizen.github.io/signal-brief/mac-widget/update.sh | bash
# 只替换 Signal 这一个文件，旧版先备份，可以重复运行。要兼容 macOS 自带的 bash 3.2 和 BSD 命令；
# 变量一律写成 ${x}，因为 bash 3.2 会把紧跟在后面的中文当成变量名的一部分。

URL="https://y8553291-netizen.github.io/signal-brief/mac-widget/signal-widget.jsx"

# Übersicht 的小组件文件夹：先读它的设置（存的是编码过的数据），再看运行中的进程，最后用默认位置
widget_dirs() {
  osascript -l JavaScript -e 'ObjC.import("Foundation"); var d = $.NSUserDefaults.alloc.initWithSuiteName("tracesOf.Uebersicht").objectForKey("widgetDirectory"); ObjC.unwrap($.NSKeyedUnarchiver.unarchiveObjectWithData(d).path)' 2>/dev/null
  ps -axww -o command= 2>/dev/null | sed -n 's/.*server\.js -d \(.*\) -p [0-9][0-9]* -s .*/\1/p'
  echo "${HOME}/Library/Application Support/Übersicht/widgets"
}

# 下载完整才算数：开头和结尾都要对得上
complete() {
  head -n 1 "$1" | grep -q '^// Signal' && tail -n 1 "$1" | grep -q '^// signal-widget:end'
}

update() {
  local new="${TMP}/signal-widget.jsx" dir seen="" found="" n=0 bak
  if ! curl -fsSL --retry 2 --connect-timeout 15 "${URL}?t=$(date +%s)" -o "${new}" || ! complete "${new}"; then
    echo "新版没有下载完整，没有动任何东西。请检查网络后再运行一次。"; return 1
  fi

  while IFS= read -r dir; do
    [ -n "${dir}" ] && [ -d "${dir}" ] || continue
    seen="${seen}${dir}
"
    found=$(find -L "${dir}" -name node_modules -prune -o -type f -name '*.jsx' -exec grep -l 'signal-brief-pos-v' {} + 2>/dev/null)
    n=$(printf '%s' "${found}" | grep -c .)
    [ "${n}" -gt 0 ] && break
  done <<DIRS
$(widget_dirs)
DIRS

  if [ "${n}" -ne 1 ]; then
    echo "应该正好有 1 份 Signal 小组件，实际找到 ${n} 份，没有动任何东西。"
    [ -n "${found}" ] && echo "${found}"
    echo "查过的文件夹："; printf '%s' "${seen}"
    return 1
  fi
  if cmp -s "${new}" "${found}"; then echo "Signal 已经是最新版，不用换。"; return 0; fi

  # 备份放在小组件文件夹之外，免得 Übersicht 把旧版也显示出来
  bak="${HOME}/Library/Application Support/Signal小组件备份"
  mkdir -p "${bak}" || { echo "建不了备份文件夹，没有替换。"; return 1; }
  bak="${bak}/signal-widget_$(date +%Y%m%d_%H%M%S).jsx"
  cp -p "${found}" "${bak}" && cmp -s "${found}" "${bak}" || { echo "备份失败，没有替换。"; return 1; }
  cat "${new}" > "${found}"
  if ! cmp -s "${new}" "${found}"; then
    cat "${bak}" > "${found}"; echo "写入失败，已换回旧版。"; return 1
  fi
  echo "已替换：${found}"
  echo "旧版备份：${bak}"
  echo "Signal 已换成最新版。"
}

main() {
  export LC_ALL=en_US.UTF-8
  TMP=$(mktemp -d) || return 1
  trap 'rm -rf "${TMP}"' EXIT
  update || { echo "结果：没有更新。把上面这几行发给 Claude。"; return 1; }
  open -gb tracesOf.Uebersicht 2>/dev/null || echo "没能打开 Übersicht，请手动打开。"
}

# 整个脚本读完才开始执行，下载到一半断开时什么都不会发生
main </dev/null
