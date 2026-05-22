# Java / Spring Hints

Load this when the scan detects Spring Boot, Spring MVC, Jakarta EE, or similar.

## Entry point

`@SpringBootApplication`-annotated class with `public static void main(String[] args)`. Usually named `Application.java` or `<Name>Application.java`. The annotation triggers component scanning of its package and subpackages.

## Routes

**Controllers:** classes annotated with `@RestController` or `@Controller`. Class-level `@RequestMapping("/prefix")` plus method-level `@GetMapping`, `@PostMapping`, etc. combine for the full path.

**Path variables:** `@PathVariable`, `@RequestParam`, `@RequestBody`, `@RequestHeader` annotations on method params map directly to `endpoints.json` param entries.

**Auth:** Spring Security's `@PreAuthorize`, `@Secured`, or a `SecurityConfig` class with `HttpSecurity` config. The latter sets up filter chains — note the gist in the auth module.

## Modules

Spring projects usually follow either:

1. **Layered:** `controller/`, `service/`, `repository/`, `model/` — modules are layers, plus optional `config/`, `security/`. Reasonable for small projects.
2. **Feature-sliced (preferred for larger):** `user/`, `order/`, `payment/` each containing their own controller/service/repository. Modules are features.

Identify which pattern is in use from the package structure under the root package.

## Data shapes

- **Entities:** `@Entity` JPA classes. Fields plus `@Column`, `@OneToMany`, etc. give the data model.
- **DTOs:** classes in `dto/` or `model/request|response/`. Use Lombok-generated getters/setters: just read the fields and annotations like `@NotNull`, `@Email`.
- **Validation:** `@Valid` on a controller param activates bean validation on the DTO. Surface validation constraints in `request_body_shape`.

## Dependency injection

Constructor-injected `final` fields tell you a class's dependencies cleanly. `@Autowired` field injection is older style but means the same thing. Every injected bean is a `calls` edge.

## Cross-cutting

- **AOP aspects:** `@Aspect` classes — note them, they affect many methods invisibly.
- **Async:** `@Async`, `@Scheduled` methods. Each `@Scheduled` is a flow candidate.
- **Transactional:** `@Transactional` boundaries are worth noting on service methods that orchestrate multi-step DB operations.

## Spring Data

`*Repository extends JpaRepository<Entity, ID>` interfaces — Spring generates implementations. Don't list every generated method; mention the repository as part of the module's public API with a note about the entity it manages.

## Spring Cloud / microservices

If you see `@FeignClient`, `@EnableEurekaClient`, or similar, the service talks to other services. List those as external dependencies in the relevant module's notes, and consider whether the project is part of a larger system the user should be aware of.
