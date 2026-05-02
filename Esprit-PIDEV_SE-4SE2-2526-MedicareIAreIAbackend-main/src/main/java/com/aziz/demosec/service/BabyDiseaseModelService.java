package com.aziz.demosec.service;

import com.aziz.demosec.Entities.BabyProfile;
import com.aziz.demosec.dto.baby.BabyDiseasePredictionItemDTO;
import com.aziz.demosec.dto.baby.BabyDiseasePredictionRequestDTO;
import com.aziz.demosec.dto.baby.BabyDiseasePredictionResponseDTO;
import com.aziz.demosec.repository.BabyProfileRepository;
import jakarta.annotation.PostConstruct;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.Resource;
import org.springframework.core.io.ResourceLoader;
import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

@Service
public class BabyDiseaseModelService {

    private static final Pattern NON_ALNUM_PATTERN = Pattern.compile("[^a-z0-9 ]");

    private final BabyProfileRepository babyProfileRepository;
    private final ResourceLoader resourceLoader;
    private final String datasetPath;

    private List<DiseaseKnowledgeRow> dataset = List.of();

    public BabyDiseaseModelService(
            BabyProfileRepository babyProfileRepository,
            ResourceLoader resourceLoader,
            @Value("${baby.disease.dataset.path:classpath:ml/baby_disease_dataset.psv}") String datasetPath) {
        this.babyProfileRepository = babyProfileRepository;
        this.resourceLoader = resourceLoader;
        this.datasetPath = datasetPath;
    }

    @PostConstruct
    public void initialize() {
        this.dataset = loadDataset();
    }

    public BabyDiseasePredictionResponseDTO predict(BabyDiseasePredictionRequestDTO request) {
        BabyProfile baby = babyProfileRepository.findById(request.getBabyId())
                .orElseThrow(() -> new IllegalArgumentException("Baby profile not found: " + request.getBabyId()));

        int ageMonths = Math.max(0, (int) ChronoUnit.MONTHS.between(baby.getBirthDate(), LocalDate.now()));

        if (ageMonths > 24) {
            throw new IllegalArgumentException("This model currently supports babies from 0 to 24 months.");
        }

        Set<String> symptomTokens = normalizeTokens(request.getSymptoms());
        if (symptomTokens.isEmpty()) {
            throw new IllegalArgumentException("At least one valid symptom is required.");
        }

        Set<String> riskTokens = normalizeTokens(request.getRiskFactors());
        int maxResults = request.getMaxResults() == null ? 3 : request.getMaxResults();

        List<BabyDiseasePredictionItemDTO> predictions = dataset.stream()
                .filter(row -> ageMonths >= row.minAgeMonths() && ageMonths <= row.maxAgeMonths())
                .map(row -> scoreRow(row, symptomTokens, riskTokens))
                .filter(item -> item.getScore() > 0)
                .sorted(Comparator.comparingDouble(BabyDiseasePredictionItemDTO::getScore).reversed())
                .limit(maxResults)
                .collect(Collectors.toList());

        if (predictions.isEmpty()) {
            predictions = dataset.stream()
                    .filter(row -> ageMonths >= row.minAgeMonths() && ageMonths <= row.maxAgeMonths())
                    .limit(maxResults)
                    .map(row -> BabyDiseasePredictionItemDTO.builder()
                            .disease(row.disease())
                            .score(0)
                            .matchedSymptoms(List.of())
                            .matchedRiskFactors(List.of())
                            .precautions(row.precautions())
                            .medicines(row.medicines())
                            .build())
                    .collect(Collectors.toList());
        }

        return BabyDiseasePredictionResponseDTO.builder()
                .babyId(baby.getId())
                .ageMonths(ageMonths)
                .generatedAt(LocalDateTime.now())
                .predictions(predictions)
                .build();
    }

    private BabyDiseasePredictionItemDTO scoreRow(DiseaseKnowledgeRow row, Set<String> symptoms, Set<String> riskFactors) {
        List<String> matchedSymptoms = row.symptoms().stream()
                .filter(symptoms::contains)
                .collect(Collectors.toList());

        List<String> matchedRiskFactors = row.riskFactors().stream()
                .filter(riskFactors::contains)
                .collect(Collectors.toList());

        double weightedHits = (matchedSymptoms.size() * 3.0) + matchedRiskFactors.size();
        double weightedTotal = (row.symptoms().size() * 3.0) + Math.max(1, row.riskFactors().size());
        double score = Math.round((weightedHits / weightedTotal) * 10000.0) / 100.0;

        return BabyDiseasePredictionItemDTO.builder()
                .disease(row.disease())
                .score(score)
                .matchedSymptoms(matchedSymptoms)
                .matchedRiskFactors(matchedRiskFactors)
                .precautions(row.precautions())
                .medicines(row.medicines())
                .build();
    }

    private List<DiseaseKnowledgeRow> loadDataset() {
        try {
            Resource resource = resourceLoader.getResource(datasetPath);
            if (!resource.exists()) {
                throw new IllegalStateException("Dataset not found at path: " + datasetPath);
            }

            List<DiseaseKnowledgeRow> rows = new ArrayList<>();
            try (BufferedReader reader = new BufferedReader(new InputStreamReader(resource.getInputStream(), StandardCharsets.UTF_8))) {
                String line;
                while ((line = reader.readLine()) != null) {
                    String trimmed = line.trim();
                    if (trimmed.isEmpty() || trimmed.startsWith("#")) {
                        continue;
                    }

                    String[] columns = trimmed.split("\\|", -1);
                    if (columns.length != 7) {
                        throw new IllegalStateException("Invalid dataset row: " + line);
                    }

                    rows.add(new DiseaseKnowledgeRow(
                            columns[0].trim(),
                            Integer.parseInt(columns[1].trim()),
                            Integer.parseInt(columns[2].trim()),
                            parseNormalizedList(columns[3]),
                            parseNormalizedList(columns[4]),
                            parseDisplayList(columns[5]),
                            parseDisplayList(columns[6])
                    ));
                }
            }

            if (rows.isEmpty()) {
                throw new IllegalStateException("Baby disease dataset is empty: " + datasetPath);
            }
            return rows;
        } catch (Exception e) {
            throw new IllegalStateException("Failed to load baby disease dataset", e);
        }
    }

    private List<String> parseNormalizedList(String raw) {
        return Arrays.stream(raw.split(";"))
                .map(String::trim)
                .filter(value -> !value.isBlank())
                .map(this::normalizeToken)
                .collect(Collectors.toList());
    }

    private List<String> parseDisplayList(String raw) {
        return Arrays.stream(raw.split(";"))
                .map(String::trim)
                .filter(value -> !value.isBlank())
                .collect(Collectors.toList());
    }

    private Set<String> normalizeTokens(List<String> values) {
        if (values == null) {
            return Set.of();
        }

        return values.stream()
                .map(this::normalizeToken)
                .filter(value -> !value.isBlank())
                .collect(Collectors.toCollection(LinkedHashSet::new));
    }

    private String normalizeToken(String value) {
        if (value == null) {
            return "";
        }

        String normalized = value.toLowerCase(Locale.ROOT).replace('-', ' ');
        normalized = NON_ALNUM_PATTERN.matcher(normalized).replaceAll(" ");
        return normalized.replaceAll("\\s+", " ").trim();
    }

    private record DiseaseKnowledgeRow(
            String disease,
            int minAgeMonths,
            int maxAgeMonths,
            List<String> symptoms,
            List<String> riskFactors,
            List<String> precautions,
            List<String> medicines) {
    }
}

