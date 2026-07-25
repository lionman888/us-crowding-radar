# Security Policy

## Supported version

安全修复目前只面向最新的 `main` 分支和最新发布版本。

## Reporting

请不要在公开 Issue 中粘贴 API Key、扫描缓存、账户信息或完整数据源响应。发现凭据泄露、任意文件读取、远程代码执行或认证绕过问题时，请通过仓库维护者公开资料中的私密联系方式报告。

## Credential boundary

- Web UI 验证成功后可把数据源 Key 保存在本机 `data/provider_credentials.json`。
- 该文件以原子方式写入，权限设为 `600`，并被 Git 忽略。
- 文件不是系统钥匙串，也不是加密保险库；共享主机或服务器部署应使用环境变量或外部密钥管理服务。
- 状态接口、日志、扫描结果、截图和测试 fixture 都不得包含 Key 原文。

## Deployment boundary

服务默认只监听 `127.0.0.1`。将服务暴露到局域网或公网前，部署者必须自行配置 TLS、身份认证、访问控制、速率限制和安全更新。详见 `docs/DEPLOYMENT.md`。
