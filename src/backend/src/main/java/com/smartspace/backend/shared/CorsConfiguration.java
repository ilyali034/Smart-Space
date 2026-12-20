package com.smartspace.backend.shared;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.CorsRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

import java.util.Arrays;

@Configuration
public class CorsConfiguration implements WebMvcConfigurer {
    @Override
    public void addCorsMappings(CorsRegistry registry) {
        String configured = System.getenv().getOrDefault("CORS_ORIGINS", "");
        String[] origins = Arrays.stream(configured.split(",")).map(String::trim).filter(value -> !value.isEmpty()).toArray(String[]::new);
        if (origins.length == 0) return;
        registry.addMapping("/api/**").allowedOrigins(origins)
                .allowedMethods("GET", "POST", "PUT", "DELETE")
                .allowedHeaders("Authorization", "Content-Type", "X-Request-ID", "X-Correlation-ID");
    }
}