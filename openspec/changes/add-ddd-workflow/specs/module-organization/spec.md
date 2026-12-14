# Spec Delta

## Purpose

采用 DDD 的项目按限界上下文组织代码目录，每个上下文自包含、对外只留一个入口，并提供一张模块地图，让助手改一个需求时只需要进一个目录、不用来回翻。

## ADDED Requirements

### Requirement: 一个上下文一个顶层目录

采用 DDD 的项目 SHALL 把业务代码放在 `contexts/<上下文名>/` 下，一个上下文一个目录；目录名用业务能力名，不用实体名、技术名或无意义编号。

#### Scenario: 新增一块业务能力

- **WHEN** 项目采用 DDD，要新增一块业务能力
- **THEN** 在 `contexts/` 下建一个以业务能力命名的目录，例如 `sales`、`fulfillment`、`billing`

#### Scenario: 目录名按业务能力而不是实体

- **WHEN** 同一个词在多个业务里含义不同，例如"订单"在销售里是报价和下单、在履约里是拣货发货
- **THEN** 按业务能力分别建目录，不为了放同一个词而合并

#### Scenario: 不建无主目录

- **WHEN** 想放"多个上下文都可能用到"的代码
- **THEN** 不建 `shared/` 或 `common/`，把它归到真正负责这件事的上下文，由那个上下文通过自己的 `api/` 暴露

### Requirement: 上下文内部按层分，对外只有 api

每个上下文 SHALL 在内部按 `domain/`、`application/`、`infrastructure/`、`api/` 分；跨上下文只能调用对方的 `api/`，不得引用对方其他目录；依赖方向从外向内，`domain/` 不依赖任何其他层。

#### Scenario: 跨上下文调用

- **WHEN** 一个上下文要使用另一个上下文的能力
- **THEN** 只调用对方的 `api/`，不引用对方的 `domain/` 或 `infrastructure/`

#### Scenario: 领域层不依赖外部

- **WHEN** 在 `domain/` 里写业务规则
- **THEN** 不引入框架、数据库驱动或 HTTP 库，只用语言标准库

#### Scenario: 改一个需求只进一个目录

- **WHEN** 需求只影响一个业务能力
- **THEN** 改动落在那一个上下文目录里，不需要改其他上下文的内部实现

### Requirement: 模块地图

采用 DDD 的项目 SHALL 在 `docs/contexts/map.md` 维护一张表，每个上下文一行，写清路径、入口、依赖谁、负责什么；新增或删除上下文时同步更新。

#### Scenario: 开工先读地图

- **WHEN** 助手在一个采用 DDD 的项目里开始改代码
- **THEN** 先读模块地图，定位到上下文再动手，不靠翻目录猜

#### Scenario: 新增上下文要更新地图

- **WHEN** 项目新增或删除一个上下文
- **THEN** 同一次改动里更新模块地图

#### Scenario: 地图属于先改的文档

- **WHEN** 方案涉及新增上下文或调整依赖关系
- **THEN** 把模块地图列进"要同步的文档"并标"先改"
