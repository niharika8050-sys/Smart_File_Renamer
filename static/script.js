let scannedFiles = [];
let selectedFolder = "";
let visibleFiles = [];

// Stores selected filenames independently from the table
let selectedFileNames = new Set();


// ==========================================
// ELEMENTS
// ==========================================

const folderPath = document.getElementById("folderPath");
const scanBtn = document.getElementById("scanBtn");

const fileTableBody =
    document.getElementById("fileTableBody");

const fileCount =
    document.getElementById("fileCount");

const message =
    document.getElementById("message");

const prefixInput =
    document.getElementById("prefix");

const startNumberInput =
    document.getElementById("startNumber");

const renameBtn =
    document.getElementById("renameBtn");

const resetBtn =
    document.getElementById("resetBtn");

const filesFound =
    document.getElementById("filesFound");

const filesReady =
    document.getElementById("filesReady");

const fileTypes =
    document.getElementById("fileTypes");

const selectAll =
    document.getElementById("selectAll");

const extensionFilter =
    document.getElementById("extensionFilter");


// ==========================================
// SHOW MESSAGE
// ==========================================

function showMessage(text, type) {

    message.textContent = text;

    message.className =
        "message " + (type || "");
}


// ==========================================
// GET PREFIX
// ==========================================

function getPrefix() {

    const prefix =
        prefixInput.value.trim();

    return prefix || "file";
}


// ==========================================
// GET START NUMBER
// ==========================================

function getStartNumber() {

    const number =
        parseInt(startNumberInput.value);

    if (
        Number.isNaN(number) ||
        number < 1
    ) {
        return 1;
    }

    return number;
}


// ==========================================
// ESCAPE HTML
// ==========================================

function escapeHtml(value) {

    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}


// ==========================================
// UPDATE STATISTICS
// ==========================================

function updateStatistics() {

    filesFound.textContent =
        scannedFiles.length;


    filesReady.textContent =
        selectedFileNames.size;


    const extensions = new Set();


    scannedFiles.forEach(file => {

        const extension =
            file.extension
                ? file.extension.toLowerCase()
                : "file";

        extensions.add(extension);

    });


    fileTypes.textContent =
        extensions.size;
}


// ==========================================
// BUILD EXTENSION FILTER
// ==========================================

function updateExtensionFilter() {

    const currentValue =
        extensionFilter.value;


    extensionFilter.innerHTML =
        `<option value="all">All File Types</option>`;


    const extensions = new Set();


    scannedFiles.forEach(file => {

        if (file.extension) {

            extensions.add(
                file.extension.toLowerCase()
            );

        }

    });


    [...extensions]
        .sort()
        .forEach(extension => {

            const option =
                document.createElement("option");


            option.value =
                extension;


            option.textContent =
                extension;


            extensionFilter.appendChild(
                option
            );

        });


    if (
        [...extensionFilter.options]
            .some(option =>
                option.value === currentValue
            )
    ) {

        extensionFilter.value =
            currentValue;

    }
}


// ==========================================
// GET FILTERED FILES
// ==========================================

function getFilteredFiles() {

    const filter =
        extensionFilter.value.toLowerCase();


    if (filter === "all") {

        return [...scannedFiles];

    }


    return scannedFiles.filter(file => {

        const extension = (
            file.extension || ""
        ).toLowerCase();


        return extension === filter;

    });
}


// ==========================================
// GET SELECTED FILES
// ==========================================

function getSelectedFiles() {

    return scannedFiles.filter(file =>
        selectedFileNames.has(file.name)
    );
}


// ==========================================
// CLEAN SELECTION
// ==========================================

function cleanSelection() {

    const availableNames =
        new Set(
            scannedFiles.map(
                file => file.name
            )
        );


    selectedFileNames =
        new Set(
            [...selectedFileNames].filter(
                name => availableNames.has(name)
            )
        );
}


// ==========================================
// SCAN FOLDER
// ==========================================

scanBtn.addEventListener(
    "click",
    async function () {

        const path =
            folderPath.value.trim();


        if (!path) {

            showMessage(
                "Please enter a folder path.",
                "error"
            );

            return;
        }


        scanBtn.disabled = true;

        scanBtn.textContent =
            "Scanning...";


        try {

            const response =
                await fetch(
                    "/scan",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json"
                        },

                        body: JSON.stringify({
                            folder_path: path
                        })
                    }
                );


            const data =
                await response.json();


            if (!data.success) {

                scannedFiles = [];

                selectedFolder = "";

                selectedFileNames.clear();

                renderFiles();

                showMessage(
                    data.message,
                    "error"
                );

                return;
            }


            scannedFiles =
                data.files;


            selectedFolder =
                data.folder;


            // Select all scanned files by default
            selectedFileNames =
                new Set(
                    scannedFiles.map(
                        file => file.name
                    )
                );


            updateExtensionFilter();

            renderFiles();


            showMessage(
                `${data.count} file(s) found successfully.`,
                "success"
            );


        } catch (error) {

            console.error(error);

            showMessage(
                "Unable to connect to the server.",
                "error"
            );


        } finally {

            scanBtn.disabled = false;

            scanBtn.textContent =
                "🔍 Scan Folder";

        }

    }
);


// ==========================================
// RENDER FILES
// ==========================================

function renderFiles() {

    fileTableBody.innerHTML = "";


    visibleFiles =
        getFilteredFiles();


    cleanSelection();


    updateStatistics();


    if (visibleFiles.length === 0) {

        fileTableBody.innerHTML = `

            <tr class="empty-row">

                <td colspan="6">

                    <div class="empty-state">

                        <div class="empty-folder">
                            📂
                        </div>

                        <h3>
                            No files found
                        </h3>

                        <p>
                            No files match the
                            selected filter.
                        </p>

                    </div>

                </td>

            </tr>

        `;


        fileCount.textContent =
            "No matching files";


        renameBtn.disabled = true;

        updateSelectAllState();

        return;
    }


    const prefix =
        getPrefix();


    const startNumber =
        getStartNumber();


    visibleFiles.forEach(
        (file, index) => {

            const number =
                startNumber + index;


            const newName =
                `${prefix}_${number}${file.extension}`;


            const row =
                document.createElement("tr");


            const isSelected =
                selectedFileNames.has(
                    file.name
                );


            row.innerHTML = `

                <td>

                    <input
                        type="checkbox"
                        class="file-checkbox"
                        data-filename="${escapeHtml(file.name)}"
                        ${isSelected ? "checked" : ""}
                    >

                </td>

                <td>
                    ${index + 1}
                </td>

                <td>
                    ${escapeHtml(file.name)}
                </td>

                <td>

                    <span class="arrow">
                        →
                    </span>

                </td>

                <td>

                    <strong>
                        ${escapeHtml(newName)}
                    </strong>

                </td>

                <td>

                    <span class="file-type">

                        ${escapeHtml(
                            file.extension || "File"
                        )}

                    </span>

                </td>

            `;


            fileTableBody.appendChild(row);

        }
    );


    fileCount.textContent =
        `${visibleFiles.length} file(s) shown`;


    renameBtn.disabled =
        selectedFileNames.size === 0;


    updateSelectAllState();

    updateStatistics();
}


// ==========================================
// SELECT ALL
// ==========================================

selectAll.addEventListener(
    "change",
    function () {

        const checkboxes =
            document.querySelectorAll(
                ".file-checkbox"
            );


        checkboxes.forEach(
            checkbox => {

                const filename =
                    checkbox.dataset.filename;


                checkbox.checked =
                    selectAll.checked;


                if (selectAll.checked) {

                    selectedFileNames.add(
                        filename
                    );

                } else {

                    selectedFileNames.delete(
                        filename
                    );

                }

            }
        );


        updateStatistics();


        renameBtn.disabled =
            selectedFileNames.size === 0;

    }
);


// ==========================================
// INDIVIDUAL CHECKBOX
// ==========================================

fileTableBody.addEventListener(
    "change",
    function (event) {

        if (
            event.target.classList.contains(
                "file-checkbox"
            )
        ) {

            const checkbox =
                event.target;


            const filename =
                checkbox.dataset.filename;


            if (checkbox.checked) {

                selectedFileNames.add(
                    filename
                );

            } else {

                selectedFileNames.delete(
                    filename
                );

            }


            updateSelectAllState();

            updateStatistics();


            renameBtn.disabled =
                selectedFileNames.size === 0;

        }

    }
);


// ==========================================
// SELECT ALL STATE
// ==========================================

function updateSelectAllState() {

    const checkboxes =
        document.querySelectorAll(
            ".file-checkbox"
        );


    if (checkboxes.length === 0) {

        selectAll.checked = false;

        selectAll.indeterminate = false;

        return;
    }


    const checkedCount =
        [...checkboxes].filter(
            checkbox =>
                checkbox.checked
        ).length;


    selectAll.checked =
        checkedCount === checkboxes.length;


    selectAll.indeterminate =
        checkedCount > 0 &&
        checkedCount < checkboxes.length;
}


// ==========================================
// EXTENSION FILTER
// ==========================================

extensionFilter.addEventListener(
    "change",
    function () {

        renderFiles();

    }
);


// ==========================================
// SETTINGS UPDATE
// ==========================================

prefixInput.addEventListener(
    "input",
    function () {

        renderFiles();

    }
);


startNumberInput.addEventListener(
    "input",
    function () {

        renderFiles();

    }
);


// ==========================================
// RENAME FILES
// ==========================================

renameBtn.addEventListener(
    "click",
    async function () {

        const selectedFiles =
            getSelectedFiles();


        if (
            !selectedFolder ||
            selectedFiles.length === 0
        ) {

            showMessage(
                "Select at least one file to rename.",
                "error"
            );

            return;
        }


        const prefix =
            getPrefix();


        const startNumber =
            getStartNumber();


        const confirmed =
            confirm(
                `Rename ${selectedFiles.length} selected file(s)?`
            );


        if (!confirmed) {

            return;

        }


        renameBtn.disabled = true;

        renameBtn.textContent =
            "Renaming...";


        try {

            const response =
                await fetch(
                    "/rename",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json"
                        },

                        body: JSON.stringify({

                            folder_path:
                                selectedFolder,

                            prefix:
                                prefix,

                            start_number:
                                startNumber,

                            selected_files:
                                selectedFiles.map(
                                    file => file.name
                                )

                        })
                    }
                );


            const data =
                await response.json();


            if (!data.success) {

                showMessage(
                    data.message,
                    "error"
                );

                return;
            }


            scannedFiles =
                data.files;


            // After successful rename,
            // select all updated files.
            selectedFileNames =
                new Set(
                    scannedFiles.map(
                        file => file.name
                    )
                );


            updateExtensionFilter();

            renderFiles();


            showMessage(
                data.message,
                "success"
            );


        } catch (error) {

            console.error(error);


            showMessage(
                "An error occurred while renaming files.",
                "error"
            );


        } finally {

            renameBtn.disabled = false;

            renameBtn.textContent =
                "✨ Rename Files";

        }

    }
);


// ==========================================
// RESET
// ==========================================

resetBtn.addEventListener(
    "click",
    function () {

        scannedFiles = [];

        selectedFolder = "";

        visibleFiles = [];

        selectedFileNames.clear();


        folderPath.value = "";

        prefixInput.value = "file";

        startNumberInput.value = "1";


        extensionFilter.innerHTML =
            `<option value="all">All File Types</option>`;


        selectAll.checked = false;

        selectAll.indeterminate = false;


        showMessage("", "");


        renderFiles();

    }
);


// ==========================================
// INITIAL STATE
// ==========================================

renderFiles();