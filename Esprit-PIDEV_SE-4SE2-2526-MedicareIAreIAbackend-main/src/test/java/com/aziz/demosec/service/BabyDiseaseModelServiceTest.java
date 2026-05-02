package com.aziz.demosec.service;

import com.aziz.demosec.Entities.BabyProfile;
import com.aziz.demosec.dto.baby.BabyDiseasePredictionRequestDTO;
import com.aziz.demosec.dto.baby.BabyDiseasePredictionResponseDTO;
import com.aziz.demosec.repository.BabyProfileRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.core.io.DefaultResourceLoader;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class BabyDiseaseModelServiceTest {

    @Mock
    private BabyProfileRepository babyProfileRepository;

    private BabyDiseaseModelService babyDiseaseModelService;

    @BeforeEach
    void setUp() {
        babyDiseaseModelService = new BabyDiseaseModelService(
                babyProfileRepository,
                new DefaultResourceLoader(),
                "classpath:ml/baby_disease_dataset.psv");
        babyDiseaseModelService.initialize();
    }

    @Test
    @DisplayName("Should rank bronchiolitis first for classic respiratory symptoms")
    void predict_ShouldRankBronchiolitisFirst() {
        BabyProfile baby = BabyProfile.builder()
                .id(1L)
                .birthDate(LocalDate.now().minusMonths(8))
                .build();

        when(babyProfileRepository.findById(1L)).thenReturn(Optional.of(baby));

        BabyDiseasePredictionRequestDTO request = new BabyDiseasePredictionRequestDTO();
        request.setBabyId(1L);
        request.setSymptoms(List.of("wheezing", "cough", "fever"));
        request.setRiskFactors(List.of("premature birth"));

        BabyDiseasePredictionResponseDTO response = babyDiseaseModelService.predict(request);

        assertFalse(response.getPredictions().isEmpty());
        assertEquals("Bronchiolitis", response.getPredictions().get(0).getDisease());
    }

    @Test
    @DisplayName("Should reject prediction when child is older than 24 months")
    void predict_ShouldRejectChildrenOlderThan24Months() {
        BabyProfile child = BabyProfile.builder()
                .id(2L)
                .birthDate(LocalDate.now().minusMonths(30))
                .build();

        when(babyProfileRepository.findById(2L)).thenReturn(Optional.of(child));

        BabyDiseasePredictionRequestDTO request = new BabyDiseasePredictionRequestDTO();
        request.setBabyId(2L);
        request.setSymptoms(List.of("fever"));

        assertThrows(IllegalArgumentException.class, () -> babyDiseaseModelService.predict(request));
    }
}

