# 离线与镜像指南

[English](OFFLINE.md) | 简体中文

本文档说明受限网络、镜像源和离线缓存的使用方式。

## 覆盖范围

`nvim-project` 当前可以缓存和复用：

- `pip` wheel
- `npm` tarball
- 插件 Git 镜像
- 指定的 GitHub Release 二进制资产
- Mason 包清单

## 目录结构

受管的离线内容位于 `vendor/offline/`：

- `selected-tools.txt`
- `system/*.txt`
- `mason/packages.txt`
- `github/repos.txt`
- `github/clone-urls.txt`
- `github/release-assets.txt`
- `github/repos/`
- `github/releases/`
- `logs/cache-status.json`
- `pip/wheels/`
- `npm/tarballs/`
- `npm/cache/`

## 基本流程

先预览离线目录和下载计划：

```bash
python3 -m tool cache-deps
```

执行缓存下载：

```bash
python3 -m tool cache-deps --execute
```

仅重试上一次失败的条目：

```bash
python3 -m tool cache-deps --execute --resume-failures
```

本地资产存在时优先从本地安装：

```bash
python3 -m tool install --group common --group python --group cpp --group nvim --execute
```

针对隔离运行时执行 bootstrap：

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

## 可恢复与增量补齐

- `cache-deps --execute` 会将命令状态写入 `vendor/offline/logs/cache-status.json`
- 再次执行时，已经成功并且本地资产仍然存在的条目会被自动跳过
- GitHub Release 资产只要目标文件已存在，就不会重复下载
- Git 镜像仓库只要本地镜像已存在，就不会重复拉取
- `--resume-failures` 只会重试状态文件中标记为失败的条目
- 所有失败项会在最后统一汇总，便于继续补齐

## 镜像环境变量

- `NVIM_PROJECT_PIP_INDEX_URL`
- `NVIM_PROJECT_PIP_EXTRA_INDEX_URL`
- `NVIM_PROJECT_NPM_REGISTRY`
- `NVIM_PROJECT_GITHUB_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_REPO_ROOT`
- `NVIM_PROJECT_MASON_REGISTRIES`

## 当前解析规则

### `pip`

- 本地 wheel 存在时优先使用
- 否则使用配置的镜像地址
- 再否则回退到默认上游

### `npm`

- 本地 tarball 存在时优先使用
- 否则使用配置的 registry 和本地 npm cache
- 再否则回退到默认上游

### 插件 Git 仓库

- 本地裸仓库镜像存在时优先使用
- 否则使用配置的 Git URL 模板
- 再否则回退到 GitHub

### GitHub Release 资产

- 将指定二进制资产缓存到 `vendor/offline/github/releases/`
- 本地缓存存在时，`install` 和 `bootstrap` 优先使用本地资产
- 解包后的二进制会安装到用户本地工具目录
- 用户 scripts/bin 目录下会生成包装脚本

### Mason Registry

- 设置了 `NVIM_PROJECT_MASON_REGISTRIES` 时优先使用该值
- 否则使用 Mason 默认行为

## 运维说明

- `cache-deps --execute` 在本地没有缓存时仍然需要网络访问
- 当前 `install` 还没有对缓存资产做 checksum 校验
- GitHub Release 覆盖范围由 `manifests/tools.toml` 驱动
- 如果升级工具版本，需要同步更新 release 资产名并重新执行 `cache-deps`
