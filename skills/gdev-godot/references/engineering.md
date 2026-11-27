# Godot 4.x 工程细则（基线 4.4）

## 场景和脚本

组装场景负责组合与传参。可复用场景不默默假定固定 `/root/Main/...` 或祖父层级；必要的上下文依赖写在接口附近。保存动态 PackedScene 时确认 `owner`，运行时父子关系不等同保存所有权。外部代码调用明确 API，不越过组件去操纵其内部孙节点。

## Resource

加载相同资源路径可能返回缓存共享对象。默认将配置 Resource 当只读；生命值、已领取、冷却等实例运行状态放实例上。需要每实例可变资源时，按数据结构选择 `resource_local_to_scene` 或受控复制并测试嵌套 Resource / Array / Dictionary；不能假定任何 `duplicate(true)` 都隔离所有引用。明确共享的状态则验证共享语义，不无条件复制。

## 信号与生命周期

`_init` 不依赖已入树子节点；`_enter_tree` 可能多次，子节点 `_ready` 早于父节点。`_ready` 通常在实例生命周期只执行一次；移出后重入不自动再次执行，需判断是否使用 `request_ready` 或设计重复进入流程。

反复打开面板的连接要幂等或有明确解除点。对象释放通常会断开相关连接，但仍存活对象的重复订阅、外部服务、timer、Tween、await 和捕获状态需要按所有权清理/失效。异步恢复时验证实例、树状态及请求代次；`is_instance_valid` 不等于仍属于当前会话。离树后是否继续处理由需求决定。

测例至少覆盖一次正常路径及相关边界：双实例、重复打开、取消、退出、异步返回。不要在高频帧中无证据地加入资源加载、磁盘写入或全树扫描；也不凭猜测引入对象池框架。

## 官方依据

- [Scene organization 4.4](https://docs.godotengine.org/en/4.4/tutorials/best_practices/scene_organization.html)：组件依赖及组织建议，不是强制目录模板。
- [Node 4.4](https://docs.godotengine.org/en/4.4/classes/class_node.html)：owner、ready、进入/退出树生命周期。
- [Resource 4.4](https://docs.godotengine.org/en/4.4/classes/class_resource.html)：缓存、local_to_scene、duplicate 的适用边界。

本页是上述机制的工程建议；没有引入未经标注的社区规则。切换 Godot 次版本时复核 API 文档，不能把 4.4 测试扩展为全部 4.x 兼容证明。
