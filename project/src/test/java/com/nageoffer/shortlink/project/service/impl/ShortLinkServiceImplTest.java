/*
 * Licensed to the Apache Software Foundation (ASF) under one or more
 * contributor license agreements.  See the NOTICE file distributed with
 * this work for additional information regarding copyright ownership.
 * The ASF licenses this file to You under the Apache License, Version 2.0
 * (the "License"); you may not use this file except in compliance with
 * the License.  You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package com.nageoffer.shortlink.project.service.impl;

import com.nageoffer.shortlink.project.common.convention.exception.ServiceException;
import com.nageoffer.shortlink.project.common.enums.VailDateTypeEnum;
import com.nageoffer.shortlink.project.config.GotoDomainWhiteListConfiguration;
import com.nageoffer.shortlink.project.dao.entity.ShortLinkDO;
import com.nageoffer.shortlink.project.dao.entity.ShortLinkGotoDO;
import com.nageoffer.shortlink.project.dao.mapper.ShortLinkGotoMapper;
import com.nageoffer.shortlink.project.dao.mapper.ShortLinkMapper;
import com.nageoffer.shortlink.project.dto.req.ShortLinkCreateReqDTO;
import com.nageoffer.shortlink.project.dto.resp.ShortLinkCreateRespDTO;
import com.nageoffer.shortlink.project.monitor.ShortLinkMetrics;
import com.nageoffer.shortlink.project.mq.producer.ShortLinkStatsSaveProducer;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.redisson.api.RBloomFilter;
import org.redisson.api.RedissonClient;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.ValueOperations;
import org.springframework.test.util.ReflectionTestUtils;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class ShortLinkServiceImplTest {

    private static HttpServer localServer;
    private static String localOriginUrl;

    @Mock
    private RBloomFilter<String> shortUriCreateCachePenetrationBloomFilter;
    @Mock
    private ShortLinkMapper shortLinkMapper;
    @Mock
    private ShortLinkGotoMapper shortLinkGotoMapper;
    @Mock
    private StringRedisTemplate stringRedisTemplate;
    @Mock
    private ValueOperations<String, String> valueOperations;
    @Mock
    private RedissonClient redissonClient;
    @Mock
    private ShortLinkStatsSaveProducer shortLinkStatsSaveProducer;
    @Mock
    private GotoDomainWhiteListConfiguration gotoDomainWhiteListConfiguration;
    @Mock
    private ShortLinkMetrics shortLinkMetrics;

    private ShortLinkServiceImpl shortLinkService;

    @BeforeAll
    static void startLocalServer() throws IOException {
        localServer = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        localServer.createContext("/target", exchange -> {
            byte[] body = "<html><head><title>test</title></head><body>ok</body></html>".getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().add("Content-Type", "text/html; charset=UTF-8");
            exchange.sendResponseHeaders(200, body.length);
            try (OutputStream os = exchange.getResponseBody()) {
                os.write(body);
            }
        });
        localServer.start();
        localOriginUrl = "http://127.0.0.1:" + localServer.getAddress().getPort() + "/target";
    }

    @AfterAll
    static void stopLocalServer() {
        if (localServer != null) {
            localServer.stop(0);
        }
    }

    @BeforeEach
    void setUp() {
        shortLinkService = new ShortLinkServiceImpl(
                shortUriCreateCachePenetrationBloomFilter,
                shortLinkGotoMapper,
                stringRedisTemplate,
                redissonClient,
                shortLinkStatsSaveProducer,
                gotoDomainWhiteListConfiguration,
                shortLinkMetrics
        );
        ReflectionTestUtils.setField(shortLinkService, "baseMapper", shortLinkMapper);
        ReflectionTestUtils.setField(shortLinkService, "createShortLinkDefaultDomain", "nurl.ink:8001");
        lenient().when(gotoDomainWhiteListConfiguration.getEnable()).thenReturn(false);
        lenient().when(stringRedisTemplate.opsForValue()).thenReturn(valueOperations);
    }

    @Test
    void createShortLinkShouldCheckBloomFilterAndRetryOnCollision() {
        when(shortUriCreateCachePenetrationBloomFilter.contains(anyString()))
                .thenReturn(true, true, false);
        when(shortLinkMapper.insert(any(ShortLinkDO.class))).thenReturn(1);
        when(shortLinkGotoMapper.insert(any(ShortLinkGotoDO.class))).thenReturn(1);

        ShortLinkCreateRespDTO resp = shortLinkService.createShortLink(buildRequest());

        assertNotNull(resp);
        assertTrue(resp.getFullShortUrl().startsWith("http://nurl.ink:8001/"));
        verify(shortUriCreateCachePenetrationBloomFilter, times(3)).contains(anyString());
        verify(shortLinkMapper, times(1)).insert(any(ShortLinkDO.class));
        verify(shortLinkGotoMapper, times(1)).insert(any(ShortLinkGotoDO.class));
        verify(valueOperations, times(1)).set(anyString(), eq(localOriginUrl), anyLong(), eq(TimeUnit.MILLISECONDS));
        verify(shortUriCreateCachePenetrationBloomFilter, times(1)).add(anyString());
    }

    @Test
    void createShortLinkShouldThrowWhenBloomFilterExceedsMaxRetries() {
        when(shortUriCreateCachePenetrationBloomFilter.contains(anyString())).thenReturn(true);

        ServiceException ex = assertThrows(ServiceException.class,
                () -> shortLinkService.createShortLink(buildRequest()));

        assertEquals("短链接频繁生成，请稍后再试", ex.getMessage());
        verify(shortUriCreateCachePenetrationBloomFilter, times(11)).contains(anyString());
        verify(shortLinkMapper, never()).insert(any(ShortLinkDO.class));
        verify(shortLinkGotoMapper, never()).insert(any(ShortLinkGotoDO.class));
    }

    @Test
    void createShortLinkShouldFallbackToDbUniqueIndexAndRetryOnDuplicateKey() {
        when(shortUriCreateCachePenetrationBloomFilter.contains(anyString())).thenReturn(false);
        when(shortLinkMapper.insert(any(ShortLinkDO.class)))
                .thenThrow(new DuplicateKeyException("duplicate short link"))
                .thenReturn(1);
        when(shortLinkGotoMapper.insert(any(ShortLinkGotoDO.class))).thenReturn(1);

        ShortLinkCreateRespDTO resp = shortLinkService.createShortLink(buildRequest());

        assertNotNull(resp);
        verify(shortLinkMapper, times(2)).insert(any(ShortLinkDO.class));
        verify(shortLinkGotoMapper, times(1)).insert(any(ShortLinkGotoDO.class));
        verify(shortUriCreateCachePenetrationBloomFilter, times(2)).add(anyString());
    }

    private ShortLinkCreateReqDTO buildRequest() {
        return ShortLinkCreateReqDTO.builder()
                .originUrl(localOriginUrl)
                .gid("gid-test")
                .createdType(1)
                .validDateType(VailDateTypeEnum.PERMANENT.getType())
                .describe("bloom filter test")
                .build();
    }
}
