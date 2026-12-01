# 个人健康管理工作台（减脂）

基于 Streamlit 的网页应用，数据持久化到 GitHub 仓库（云端部署时），本地开发时存本地 JSON 文件。

## 本地启动

```bash
pip3 install -r requirements.txt
streamlit run app.py
```

浏览器自动打开 `http://localhost:8501`。手机与电脑连同一 Wi-Fi 时，可访问 `http://<电脑IP>:8501`。

## 云端部署（手机随时随地可用）

1. 注册 GitHub，新建一个 **Private** 仓库（如 `health-dashboard`）
2. 把本项目文件上传到该仓库
3. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token，勾选 `repo` 权限，复制 token
4. 注册 Streamlit Community Cloud（share.streamlit.io，用 GitHub 登录）→ New app → 选仓库、main 分支、app.py → Deploy
5. 部署后在 App 的 Settings → Secrets 里填入：
   ```toml
   GITHUB_TOKEN = "你的token"
   GITHUB_REPO = "用户名/health-dashboard"
   ```
6. 手机浏览器打开应用 URL，Safari 可「添加到主屏幕」当 App 用

## 功能

- 📊 概览：体重趋势、近 7 天摄入 vs 消耗、数据导出/导入备份
- 👤 身体数据：BMI / BMR / TDEE / 减脂热量预算自动计算，目标体重与减脂速度反推
- ⚖️ 体重记录：每日体重 + 7 日均线 + 目标线
- 🍚 饮食：内置 50+ 常见食物热量表（支持自定义添加），按餐次记录，宏量营养素估算，每周六自动生成下一周饮食计划
- 🏃 运动：MET 值估算消耗热量
- 🗓️ 月历与计划：月历展示经期（实际+预测）、月度训练计划与打卡；每月 1 号自动生成当月 Jo姐/帕梅拉风格训练计划，经期自动切换休息

## 数据说明

- 本地模式：数据在 `data/health.json`
- 云端模式：数据在 GitHub 仓库的 `data/health.json`（每次保存自动 commit，有完整历史记录可回滚）
- 概览页支持导出 JSON 备份
- 减脂热量预算 = TDEE − 500 kcal，且不低于基础代谢 BMR；食物热量为常见平均值，仅供参考
