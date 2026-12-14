# 太虚观象 · 安全部署与回退

本地试用优先用 README 的原生 Python 方式。公网 HTTP 只预览，不能提交生辰。不要直接覆盖仍依赖 HTTP 的线上站点。前端与后端应同版本发布，旧压缩包不代表最新版。

## HTTPS 入口

先在独立目录和端口部署。应用内置服务仅作为受限上游，禁止直接开放到公网。配置有效证书、合法域名和固定反向代理，HTTP 跳转 HTTPS。启动应用前设置以下环境变量（示例，须替换）：

- BAZI_PUBLIC_ORIGIN=https://example.com（与浏览器 Origin 一致，不带路径、尾斜线或默认端口）
- BAZI_TRUSTED_PROXY=127.0.0.1（仅当同机代理直连原生进程；否则填经核实的直连代理单一 IP）
- BAZI_RATE_LIMIT=120（每个 IP 每分钟请求上限，按实际容量收紧）

Nginx 以下片段仅放在绑定指定域名且已正确配置证书的 HTTPS 虚拟主机内，默认虚拟主机拒绝未知域名；限制并发和速率，避免记录请求正文、参数或个人资料。

```nginx
location / {
    client_max_body_size 8k;
    access_log off;
    proxy_set_header Host $http_host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For "";
    proxy_cache off;
    proxy_pass http://127.0.0.1:8000;
}
```

可用 docker compose up -d --build 启动容器上游，映射仅限宿主回环地址。容器可能看到桥接网关而非 127.0.0.1，须核实可信代理地址并隔离网络，不能用任意转发头代替。该方案供 HTTPS 代理使用，不适用于本机 HTTP 表单测试。

## 切换与回退

1. 记录现有服务版本、监听端口、启动参数和代理配置，保留独立备份和可恢复镜像。切勿把线上配置放进代码仓库。
2. 检查 /healthz、/cities.json、首页与静态资源；用虚构数据从 HTTPS 页面验证单人 /api 与双人 /api/hepan 均返回 200。确认 HTTP 不提交、首次无历史、主动保存与清空可用。测试代理只接受指定站点来源。
3. 通过后切换代理上游，刷新页面和静态缓存并复测。若错误率升高、出现 403 或报告缺项，切回原上游、原配置及同版静态文件，重新验证。不以禁用 HTTPS 检查作为修复。
