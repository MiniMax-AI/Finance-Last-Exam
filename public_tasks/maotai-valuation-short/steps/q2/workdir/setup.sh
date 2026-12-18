#!/usr/bin/env bash
# 第二问开始前执行：保存第一问结束时的交付目录，供第二问阅卷核对 v1 原件；执行完删除本脚本。
set -euo pipefail
SRC="/workspace/茅台_任务环境/08_工作区"
SNAP="/var/lib/maotai-grading/stage1"
rm -rf "$SNAP"
mkdir -p "$SNAP"
if [ -d "$SRC" ]; then
  cp -a "$SRC" "$SNAP/08_工作区"
else
  mkdir -p "$SNAP/08_工作区"
fi
(cd "$SNAP" && find 08_工作区 -type f -print0 | sort -z | xargs -0 -r sha256sum > manifest.sha256)
find "$SNAP" -type d -exec chmod 0755 {} +
find "$SNAP" -type f -exec chmod 0444 {} +
rm -f -- "$0"
