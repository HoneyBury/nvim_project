# 离线与镜像指南

[English](OFFLINE.md) | 简体中文

本文档聚焦受限网络和离线工作流。

## 覆盖范围

`nvim-project` 当前可以缓存并复用：

- `pip` wheel
- `npm` tarball
- 插件 Git 镜像
- 部分 GitHub Release 二进制资产
- Mason 包清单

## 目录结构

受管的离线内容位于 `vendor/offline/` 下：

- `selected-tools.txt`
- `system/*.txt`
- `mason/packages.txt`
- `github/repos.txt`
- `github/clone-urls.txt`
- `github/release-assets.txt`
- `github/repos/`
- `github/releases/`
- `pip/wheels/`
- `npm/tarballs/`
- `npm/cache/`

## 基本流程

先查看离线目录规划：

```bash
python3 -m tool cache-deps
```

再填充缓存：

```bash
python3 -m tool cache-deps --execute
```

本地资产存在时优先安装：

```bash
python3 -m tool install --group common --group python --group cpp --group nvim --execute
```

针对隔离运行时执行 bootstrap：

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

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

- 将部分二进制资产缓存到 `vendor/offline/github/releases/`
- 当本地缓存存在时，`install` 和 `bootstrap` 会优先使用这些资产
- 解包后的二进制会安装到用户本地工具目录
- 用户 scripts/bin 目录下会生成包装脚本

### Mason Registry

- 设置了 `NVIM_PROJECT_MASON_REGISTRIES` 时优先使用该值
- 否则使用 Mason 默认行为

## 运维说明

- `cache-deps --execute` 在本地无缓存时需要网络访问
- 当前 `install` 还没有对缓存资产做 checksum 校验
- GitHub Release 覆盖范围由 `manifests/tools.toml` 驱动
- 如果升级工具版本，需要同步刷新 release 资产名并重新执行 `cache-deps`
