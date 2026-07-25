# Deployment

## Local workstation

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install .
us-crowding-radar serve
```

打开 `http://127.0.0.1:8786`。这是默认且推荐的使用方式。

## Linux service

建议使用独立系统用户，并让服务继续监听回环地址：

```ini
[Unit]
Description=US Crowding Radar
After=network-online.target

[Service]
Type=simple
User=crowding-radar
WorkingDirectory=/opt/us-crowding-radar
Environment=US_CROWDING_RADAR_HOME=/var/lib/us-crowding-radar
EnvironmentFile=/etc/us-crowding-radar.env
ExecStart=/opt/us-crowding-radar/.venv/bin/us-crowding-radar serve --host 127.0.0.1 --port 8786
Restart=on-failure
UMask=0077

[Install]
WantedBy=multi-user.target
```

首次创建数据目录：

```bash
sudo install -d -o crowding-radar -g crowding-radar -m 700 /var/lib/us-crowding-radar
sudo install -m 600 /dev/null /etc/us-crowding-radar.env
```

服务器环境更适合通过 `CLAWBY_API_KEY` 环境变量提供凭据，避免在 Web 页面中保存 Key。

## Remote access

最简单的远程访问方式是 SSH 隧道：

```bash
ssh -L 8786:127.0.0.1:8786 user@example-server
```

然后在本机打开 `http://127.0.0.1:8786`。

若使用反向代理对外提供服务，必须额外配置 HTTPS、身份认证、访问控制和请求速率限制。当前应用不自带多用户账户系统，不应直接裸露在公网。

## Persistent files

运行状态写入 `US_CROWDING_RADAR_HOME` 指定目录；未配置时使用项目内 `data/`。备份观察名单、偏好和历史前，应确认备份介质的访问权限。凭据文件不应进入普通源码或公开备份。

## Upgrade

停止服务、备份数据目录、更新代码或安装包，运行测试后再启动服务。发布包升级不应删除数据目录。
