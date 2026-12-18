// Appends a build footer to every page, the same line the status
// dashboard ends with. The footer is added in the browser, not to the
// markdown, so mdbook's search does not index it on every page.
(function () {
    var main = document.querySelector("#content main");
    if (!main) {
        return;
    }
    var footer = document.createElement("footer");
    footer.className = "build-footer";
    var build = window.dictkBuild;
    if (!build) {
        footer.textContent = "Local build.";
    } else {
        var ref = document.createElement("code");
        ref.textContent = build.ref_name;
        var link = document.createElement("a");
        link.href = "https://github.com/" + build.repository + "/commit/" + build.sha;
        var sha = document.createElement("code");
        sha.textContent = build.sha.slice(0, 8);
        link.appendChild(sha);
        footer.append("Generated " + build.timestamp + " from ", ref, " at commit ", link, ".");
    }
    main.appendChild(footer);
})();
