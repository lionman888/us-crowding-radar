# Contributing

感谢你帮助改进 US Crowding Radar。

## 开发环境

项目要求 Python 3.10 或更新版本，运行时没有第三方依赖。

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
python3 -m unittest discover -s tests -v
node --check us_crowding_radar/web/app.js
python3 scripts/release_check.py
```

## 提交原则

- 不得提交真实 API Key、缓存、扫描历史、观察名单或通知配置。
- 新增或修改外部接口字段时，必须补充脱敏 fixture 和字段契约测试。
- 评分变更必须同步更新 `docs/SCORING.md`，并提升评分版本。
- 明确区分 mock 测试和真实集成测试；默认测试不得产生外部调用。
- 保持服务默认绑定 `127.0.0.1`，不得加入交易执行能力。

提交 Pull Request 前，请说明行为变化、测试结果、数据契约影响和已知限制。
