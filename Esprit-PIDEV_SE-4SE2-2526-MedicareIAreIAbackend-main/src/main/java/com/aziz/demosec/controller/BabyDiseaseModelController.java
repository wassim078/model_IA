package com.aziz.demosec.controller;

import com.aziz.demosec.dto.baby.BabyDiseasePredictionRequestDTO;
import com.aziz.demosec.dto.baby.BabyDiseasePredictionResponseDTO;
import com.aziz.demosec.service.BabyDiseaseModelService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/baby-care/disease-model")
@RequiredArgsConstructor
@CrossOrigin(origins = "*")
public class BabyDiseaseModelController {

    private final BabyDiseaseModelService babyDiseaseModelService;

    @PostMapping("/predict")
    public ResponseEntity<BabyDiseasePredictionResponseDTO> predict(@Valid @RequestBody BabyDiseasePredictionRequestDTO request) {
        return ResponseEntity.ok(babyDiseaseModelService.predict(request));
    }
}

