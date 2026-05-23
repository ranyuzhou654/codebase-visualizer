# Java / Spring 提示

扫描检测到 Spring Boot、Spring MVC、Jakarta EE 或类似框架时加载。

## 入口点

带 `@SpringBootApplication` 注解且有 `public static void main(String[] args)` 的类。通常命名为 `Application.java` 或 `<Name>Application.java`。该注解会触发所在包及子包的 component scanning。

## 路由

**Controllers：** 带 `@RestController` 或 `@Controller` 的类。类级 `@RequestMapping("/prefix")` 和方法级 `@GetMapping`、`@PostMapping` 等合成完整路径。

**路径变量：** 方法参数上的 `@PathVariable`、`@RequestParam`、`@RequestBody`、`@RequestHeader` 可直接映射到 `endpoints.json` 的 param 条目。

**认证：** Spring Security 的 `@PreAuthorize`、`@Secured`，或带 `HttpSecurity` 配置的 `SecurityConfig` 类。后者定义 filter chain；在 auth 模块中说明要点。

## 模块

Spring 项目通常两种模式：

1. **分层：** `controller/`、`service/`、`repository/`、`model/`。小项目中模块可以是层，再加可选 `config/`、`security/`。
2. **按 feature 切分（大项目优先）：** `user/`、`order/`、`payment/` 各自包含 controller/service/repository。模块就是 feature。

从根包下 package 结构识别使用了哪种模式。

## 数据形态

- **Entities：** JPA `@Entity` 类。字段和 `@Column`、`@OneToMany` 等给出数据模型。
- **DTOs：** `dto/` 或 `model/request|response/` 中的类。Lombok 生成 getter/setter 时，直接读字段和 `@NotNull`、`@Email` 等注解。
- **校验：** controller 参数上的 `@Valid` 会触发 bean validation。在 `request_body_shape` 中体现约束。

## 依赖注入

构造函数注入的 `final` 字段能清晰展示 class 依赖。`@Autowired` 字段注入较旧，但语义相同。每个注入 bean 都是一条 `calls` 边。

## 横切关注点

- **AOP aspects：** `@Aspect` 类。需要说明，因为它们会隐式影响许多方法。
- **Async：** `@Async`、`@Scheduled` 方法。每个 `@Scheduled` 都是 flow 候选。
- **Transactional：** 编排多步 DB 操作的 service 方法上，`@Transactional` 边界值得记录。

## Spring Data

`*Repository extends JpaRepository<Entity, ID>` 接口由 Spring 生成实现。不要枚举每个生成方法；把 repository 作为模块公共 API，并说明管理哪个实体。

## Spring Cloud / 微服务

看到 `@FeignClient`、`@EnableEurekaClient` 等，说明服务会调用其他服务。在相关模块 notes 中列外部依赖，并考虑项目是否只是更大系统的一部分。
