package com.smartspace.backend;

import com.smartspace.backend.entities.ApiTokenEntity;
import com.smartspace.backend.repositories.ApiTokenRepository;
import com.smartspace.backend.services.TokenService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class BackendApplicationTests {
	@LocalServerPort
	int port;
	@Autowired
	ApiTokenRepository tokens;

	@Test
	void contextLoads() {
	}

	@Test
	void healthIsPublicAndReturnsRequestId() throws Exception {
		HttpResponse<String> response = get("/api/v1/health");
		assertEquals(200, response.statusCode());
		assertTrue(response.body().contains("\"status\":\"ok\""));
		assertNotNull(response.headers().firstValue("X-Request-ID").orElse(null));
	}

	@Test
	void protectedApiRequiresBearerToken() throws Exception {
		HttpResponse<String> response = get("/api/v1/devices");
		assertEquals(401, response.statusCode());
		assertTrue(response.body().contains("missing bearer token"));
	}

	@Test
	void validPythonCompatibleTokenCanCreateDevice() throws Exception {
		String rawToken = "ss_java_backend_test_token";
		ApiTokenEntity token = new ApiTokenEntity();
		token.setId(java.util.UUID.randomUUID());
		token.setName("integration-test");
		token.setTokenHash(TokenService.hash(rawToken));
		token.setRole("admin");
		tokens.saveAndFlush(token);

		HttpRequest request = HttpRequest.newBuilder(URI.create("http://localhost:" + port + "/api/v1/devices"))
				.header("Authorization", "Bearer " + rawToken)
				.header("Content-Type", "application/json")
				.POST(HttpRequest.BodyPublishers.ofString("{\"slug\":\"java_test_device\",\"name\":\"Java test\",\"type\":\"smart_light\",\"capabilities\":[\"on_off\"]}"))
				.build();
		HttpResponse<String> response = HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString());
		assertEquals(201, response.statusCode(), response.body());
		assertTrue(response.body().contains("\"slug\":\"java_test_device\""));
	}

	private HttpResponse<String> get(String path) throws Exception {
		HttpRequest request = HttpRequest.newBuilder(URI.create("http://localhost:" + port + path)).GET().build();
		return HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString());
	}

}
